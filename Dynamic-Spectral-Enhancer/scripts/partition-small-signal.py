#!/usr/bin/env python3
"""Measure a section-state reduction of the native linearized circuit."""

import argparse
import csv
import os
from pathlib import Path
import sys

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np
from scipy import linalg

from generate_nodal_deck import Export, expanded_deck


class Section:
    def __init__(self, conductance, capacitance, cutoff_hz):
        self.inverse_g = linalg.inv(conductance)
        mass = self.inverse_g @ capacitance
        cutoff = 1 / (2 * np.pi * cutoff_hz)

        def retained(real, imag):
            value = complex(real, imag)
            return value.real > 0 and abs(value) >= cutoff

        schur, basis, count = linalg.schur(mass, output="real", sort=retained)
        self.count = count
        self.slow = schur[:count, :count]
        fast = schur[count:, count:]
        spatial = basis[:, :count]
        algebraic = basis[:, count:]
        if count and len(fast):
            link = linalg.solve_sylvester(self.slow, -fast, -schur[:count, count:])
        else:
            link = np.zeros((count, len(fast)))
        self.project = (spatial.T - link @ algebraic.T) @ self.inverse_g
        self.reconstruct = spatial
        self.fast_moment = (algebraic + spatial @ link) @ fast @ algebraic.T @ self.inverse_g

    def solve(self, frequency, source):
        s = 2j * np.pi * frequency
        # Retain the exact frequency-dependent resolvent of the selected
        # modes. Fast states retain their static and first-order response.
        projected = self.project @ source
        change = linalg.solve(np.eye(self.count) + s * self.slow, -s * self.slow @ projected)
        return self.inverse_g @ source - s * self.fast_moment @ source + self.reconstruct @ change


def read_reference(path):
    with path.open("rb") as stream:
        header = np.fromfile(stream, dtype="<i4", count=4)
        if len(header) != 4:
            raise ValueError("Incomplete linearization header")
        n, input_node, pin4, primary = header
        data = np.fromfile(stream, dtype="<f8")
    if len(data) != n * (2 * n + 1) or not np.isfinite(data).all():
        raise ValueError("Invalid linearization matrix data")
    return (data[:n*n].reshape(n, n), data[n*n:2*n*n].reshape(n, n),
            data[2*n*n:], input_node, pin4, primary)


def response(G, C, source, sections, ports, frequency):
    s = 2j * np.pi * frequency
    plan = G + s * C
    retained = plan[np.ix_(ports, ports)].copy()
    port_rhs = source[ports].astype(complex)
    pending = []
    for ids, model in sections:
        Ip = plan[np.ix_(ids, ports)]
        pI = plan[np.ix_(ports, ids)]
        local = model.solve(frequency, np.column_stack((source[ids], Ip)))
        retained -= pI @ local[:, 1:]
        port_rhs -= pI @ local[:, 0]
        pending.append((ids, local))
    v = np.empty_like(source, dtype=complex)
    v[ports] = linalg.solve(retained, port_rhs)
    for ids, local in pending:
        v[ids] = local[:, 0] - local[:, 1:] @ v[ports]
    return v


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("linearization", type=Path)
    p.add_argument("--ngspice", default="ngspice")
    p.add_argument("--cutoff-hz", nargs="+", type=float, default=[200000, 1000000])
    p.add_argument("--retain-series-midpoints", action="store_true")
    args = p.parse_args()
    if any(not np.isfinite(f) or f <= 0 for f in args.cutoff_hz):
        p.error("Cutoffs must be finite and positive")

    circuit = Export()
    circuit.rows(expanded_deck(args.ngspice, "encode"))
    if not args.retain_series_midpoints:
        circuit.reduce_series_capacitors()
    labels, _ = circuit.partition()
    mapping = {name: np.array([node - len(circuit.voltages) for node, owner in labels.items()
                              if owner == name]) for name in sorted(set(labels.values()))}
    ports = mapping.pop("ports")
    G, C, source, input_node, pin4, primary = read_reference(args.linearization)
    if len(G) != len(labels):
        raise ValueError("Linearization does not match the partitioned deck")
    freq = np.unique(np.r_[np.geomspace(30, 20000, 225), 850, 10000, 15000, 20000])
    exact = [linalg.solve(G + 2j * np.pi * f * C, source) for f in freq]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("cutoff_hz", "retained_internal_modes", "frequency_hz", "node",
                     "gain_error_db", "phase_error_deg"))
    for cutoff in args.cutoff_hz:
        sections = [(ids, Section(G[np.ix_(ids, ids)], C[np.ix_(ids, ids)], cutoff))
                    for ids in mapping.values()]
        count = sum(model.count for _, model in sections)
        for f, full in zip(freq, exact, strict=True):
            reduced = response(G, C, source, sections, ports, f)
            for node, label in ((pin4, "pin4"), (primary, "line")):
                ratio = (reduced[node] / reduced[input_node]) / (full[node] / full[input_node])
                writer.writerow((cutoff, count, f, label, 20 * np.log10(abs(ratio)),
                                 np.angle(ratio, deg=True)))


if __name__ == "__main__":
    main()
