#!/usr/bin/env python3
"""Export flattened ADC 441 topology and numerical DC seeds for native C++."""

import argparse
from io import StringIO
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from ideal_audio import BENCH, PROCESSING, make_deck, run_spice

SCALES = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3,
          "k": 1e3, "meg": 1e6, "g": 1e9, "t": 1e12}
MODEL_PATTERN = re.compile(r"\.model\s+(\S+)\s+(\w+)\s*\(?(.+?)\)?")
PARAMETER = re.compile(r"(\w+)\s*=\s*([^\s,)]+)")
ELEMENT = re.compile(r"^\s*\d+\s*:\s+(\S.+)$")
FIELDS = dict(
    bjt="is bf br nf nr vaf var ikf ikr ise isc ne nc nk cje vje mje cjc vjc mjc fc tf tr xtf vtf itf xcjc",
    fet="is vto beta lambda cgs cgd pb fc",
    diode="is n isr nr ikf cjo vj m fc tt bv ibv",
)
DEFAULTS = {"is": 1e-14, "bf": 100, "br": 1, "nf": 1, "nr": 1, "ne": 1.5, "nc": 2,
            "nk": .5, "vje": .75, "vjc": .75, "mje": .33, "mjc": .33, "fc": .5,
            "xcjc": 1, "vto": -2, "beta": 1e-4, "pb": 1, "n": 1, "vj": 1, "m": .5,
            "ibv": .001}


def spice_number(value):
    match = re.fullmatch(r"([-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?\d+)?)([a-z]*)", value)
    if not match:
        raise ValueError(f"Unsupported SPICE number {value}")
    magnitude, suffix = match.groups()
    return float(magnitude) * (SCALES[suffix] if suffix else 1)


def expanded_deck(executable, mode):
    with TemporaryDirectory(prefix="cat22-flat-") as folder:
        path = Path(folder) / "export.cir"
        path.write_text(make_deck(mode) + ".control\nlisting expand\nquit\n.endc\n.end\n",
                        encoding="ascii")
        output = subprocess.check_output([executable, "-n", "-b", str(path)], cwd=BENCH,
                                         text=True, stderr=subprocess.STDOUT)
    return [match[1].lower() for line in output.splitlines() if (match := ELEMENT.fullmatch(line))][1:]


class Export:
    def __init__(self):
        self.nodes = {}
        self.voltages = [0.0, 0.0]
        self.resistors = []
        self.capacitors = []
        self.semiconductors = dict(bjt=[], fet=[], diode=[])
        self.models = {}
        self.internal = []

    def node(self, name):
        if name not in self.nodes:
            self.nodes[name] = max(self.nodes.values(), default=-1) + 1
        return self.nodes[name]

    def resistor(self, a, b, ohms, mode_mask=7):
        self.resistors.append((a, b, 1 / ohms, mode_mask))

    def semiconductor(self, kind, ports, name):
        model_type, fields = self.models[name]
        pins = list(ports)
        series = {"bjt": ("rc", "rb", "re"), "fet": ("rd", "", "rs"),
                  "diode": ("rs", "")}[kind]
        for index, parameter in enumerate(series):
            ohms = fields.get(parameter, 0)
            if ohms:
                original = pins[index]
                label = f"$internal{len(self.internal)}"
                pins[index] = self.node(label)
                self.internal.append((label, original))
                self.resistor(original, pins[index], ohms)
        values = [fields.get(field, DEFAULTS.get(field, 0)) for field in FIELDS[kind].split()]
        if kind == "bjt":
            values.insert(0, -1 if model_type == "pnp" else 1)
            if fields.get("xcjc", 1) != 1 and pins[1] != ports[1]:
                self.capacitors.append((ports[1], pins[0], (1 - fields["xcjc"]) * fields["cjc"]))
        self.semiconductors[kind].append((*pins, values))

    def rows(self, lines):
        self.nodes = {"0": 0, "src": 1}
        for line in lines:
            if line.startswith(".model"):
                match = MODEL_PATTERN.fullmatch(line)
                if not match:
                    raise ValueError(line)
                name, model_type, body = match.groups()
                self.models[name] = model_type, {key: spice_number(value)
                                                 for key, value in PARAMETER.findall(body)}
        for line in lines:
            key, *tokens = line.split()
            if key.startswith("v") and key not in ("vin", "vencode"):
                if tokens[1] != "0":
                    raise ValueError(f"Unknown voltage source type: {line}")
                self.node(tokens[0])
                self.voltages.append(spice_number(tokens[2]))
        self.nodes["record"] = self.node("send")
        for line in lines:
            key, *tokens = line.split()
            code = key[0]
            if code == "r":
                a, b, value = tokens
                mask = 7
                match = re.fullmatch(r"r\.xbands\.xband([1-4])\.r09", key)
                if match:
                    mask = 5 if int(match[1]) <= 2 else 3  # Stock+Boom or Stock+Vocal
                self.resistor(self.node(a), self.node(b), spice_number(value), mask)
            elif code == "c":
                a, b, value = tokens
                self.capacitors.append((self.node(a), self.node(b), spice_number(value)))
            elif code in ("q", "j", "d"):
                *ports, name = tokens
                self.semiconductor({"q": "bjt", "j": "fet", "d": "diode"}[code],
                                   [self.node(port) for port in ports], name)
            elif code not in ".v":
                raise ValueError(f"Unsupported element: {line}")

    def seeds(self, executable):
        words = list(self.nodes)
        regular = [name for name in words if name not in ("0", "record") and not name.startswith("$")]
        vectors = " ".join(f"v({node})" for node in regular)
        for mode in PROCESSING:
            deck = make_deck(mode)
            wave = run_spice(executable, deck, f"op\nwrdata @WAVE@ {vectors}")
            raw = np.loadtxt(StringIO(wave), skiprows=1, ndmin=2)[0, 1:]
            if len(raw) != len(regular):
                raise ValueError("Wrong count in operating point export")
            voltage = np.zeros(max(self.nodes.values()) + 1)
            for node, value in zip(regular, raw, strict=True):
                voltage[self.nodes[node]] = value
            for node, external_id in self.internal:
                voltage[self.nodes[node]] = voltage[external_id]
            yield voltage

    def write(self, destination, seeds):
        def values(row):
            return ", ".join(("{" + values(x) + "}") if isinstance(x, (list, np.ndarray))
                             else format(x, ".15g") for x in row)

        with destination.open("w", encoding="ascii") as out:
            print("// Generated from ideal-rail-audio.cir and locally sourced model files.", file=out)
            print("#pragma once\nnamespace dse::deck {", file=out)
            print(f"inline constexpr int nodeCount = {max(self.nodes.values()) + 1};", file=out)
            print(f"inline constexpr int knownCount = {len(self.voltages)};", file=out)
            print(f"inline constexpr int output = {self.nodes['primary']};", file=out)
            print(f"inline constexpr int input = {self.nodes['input']};", file=out)
            print(f"inline constexpr int pin4 = {self.nodes['output2']};", file=out)
            print("inline constexpr int bandOutputs[] = {" +
                  values([self.nodes[f"b{i}_out"] for i in range(1, 5)]) + "};", file=out)
            print("inline constexpr int mix = " + str(self.nodes["mix"]) + ";", file=out)
            print("inline constexpr double dc[3][nodeCount] = {", file=out)
            for seed in seeds:
                print("    {" + values(seed) + "},", file=out)
            print("};", file=out)
            for ctype, name, data in (
                ("Resistor", "resistors", self.resistors), ("Capacitor", "capacitors", self.capacitors),
                ("Bjt", "bjts", self.semiconductors["bjt"]),
                ("Fet", "fets", self.semiconductors["fet"]),
                ("Diode", "diodes", self.semiconductors["diode"]),
            ):
                print(f"inline constexpr {ctype} {name}[] = {{", file=out)
                for row in data:
                    print("    {" + values(row) + "},", file=out)
                print("};", file=out)
            print("}", file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ngspice", default="ngspice")
    args = parser.parse_args()
    exporter = Export()
    exporter.rows(expanded_deck(args.ngspice, "encode"))
    exporter.write(args.output, list(exporter.seeds(args.ngspice)))


if __name__ == "__main__":
    main()
