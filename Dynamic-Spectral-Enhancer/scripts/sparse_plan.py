"""Compile the circuit's sparse Newton matrix to a fixed elimination schedule."""

from itertools import combinations
from typing import TextIO


class SparsePlan:
    def __init__(self, count, fixed, terminal_groups, sections=None, band_ports=()):
        self.fixed = fixed
        self.graph = [set() for _ in range(count)]
        for terminals in terminal_groups:
            for a, b in combinations(sorted({node for node in terminals if node >= fixed}), 2):
                self.graph[a].add(b)
                self.graph[b].add(a)

        remaining = set(range(fixed, count))
        self.sections = sections or dict.fromkeys(remaining, "circuit")
        ordering = ("input", "band1", "band2", "band3", "band4", "output", "ports")
        rank = {name: i for i, name in enumerate(ordering)} if sections else {"circuit": 0}
        self.rows = [-1] * count
        self.pivots = []
        while remaining:
            pivot = min(remaining, key=lambda n: (rank[self.sections[n]], len(self.graph[n] & remaining), n))
            remaining.remove(pivot)
            neighbors = sorted(self.graph[pivot] & remaining)
            for a, b in combinations(neighbors, 2):
                self.graph[a].add(b)
                self.graph[b].add(a)
            self.rows[pivot] = len(self.pivots)
            self.pivots.append((pivot, neighbors))

        self.band_nodes = []
        self.band_slots = {}
        self.port_updates = {}
        self.batch = []
        self.slots = {}
        nodes_by_row = [node for node, _ in self.pivots]
        pairs = [(node, column) for node in nodes_by_row
                 for column in sorted(self.graph[node] | {node}, key=self.rows.__getitem__)]
        if band_ports:
            self.pack_bands(band_ports)
        for pair in pairs:
            if pair not in self.slots:
                self.slots[pair] = len(self.slots)

    def pack_bands(self, ports):
        interiors = [[n for n, section in self.sections.items() if section == f"band{i}"]
                     for i in range(1, 5)]
        self.band_nodes = [nodes + list(port) for nodes, port in zip(interiors, ports, strict=True)]
        split = len(interiors[0])
        canonical = []
        for lane in range(4):
            nodes = self.band_nodes[lane]
            role = {node: i for i, node in enumerate(nodes)}
            local = [(role[pivot], sorted(role[n] for n in neighbors))
                     for pivot, neighbors in self.pivots if pivot in role and role[pivot] < split]
            if lane == 0:
                canonical = local
            if local != canonical:
                raise ValueError("The four bands have different elimination graphs")
        self.batch = canonical
        first_band_row = min(self.rows[node] for nodes in interiors for node in nodes)
        for pivot_index, (role, _) in enumerate(canonical):
            for lane, nodes in enumerate(self.band_nodes):
                self.rows[nodes[role]] = first_band_row + 4 * pivot_index + lane
        for index, rep in enumerate(self.band_nodes[0][:split]):
            for terminal in sorted(self.graph[rep] | {rep}):
                if terminal not in self.band_nodes[0]:
                    raise ValueError("Unexpected band boundary")
                other = self.band_nodes[0].index(terminal)
                pairs = ((nodes[index], nodes[other]) for nodes in self.band_nodes)
                for pair in pairs:
                    self.slots[pair] = len(self.slots)
                if other >= split:
                    for nodes in self.band_nodes:
                        self.slots[nodes[other], nodes[index]] = len(self.slots)
        for pivot, neighbors in canonical:
            assert pivot < split
            for a in neighbors:
                for b in neighbors:
                    if a >= split and b >= split and (a, b) not in self.port_updates:
                        self.port_updates[a, b] = len(self.port_updates)

    def band_address(self, a, b):
        pair = (self.band_nodes[0][a], self.band_nodes[0][b])
        if (a, b) in self.port_updates:
            return f"coupling + {4 * self.port_updates[a, b]}"
        start = self.slots[pair]
        assert all(self.slots[nodes[a], nodes[b]] == start + lane
                   for lane, nodes in enumerate(self.band_nodes))
        return f"a + {start}"

    def emit(self, stream: TextIO, resistors, capacitors):
        print("namespace dse::schedule {", file=stream)
        print(f"inline constexpr int entries = {len(self.slots)};", file=stream)
        print("// Elimination order: " + ", ".join(
            f"{name} ({sum(group == name for group in self.sections.values())})"
            for name in dict.fromkeys(self.sections[n] for n, _ in self.pivots)), file=stream)
        print("inline constexpr int row[] = {" + ", ".join(map(str, self.rows)) + "};", file=stream)
        columns, slots, offsets = [], [], [0]
        for node in range(self.fixed, len(self.rows)):
            for column in sorted(self.graph[node] | {node}):
                columns.append(column)
                slots.append(self.slots[node, column])
            offsets.append(len(columns))
        for name, values in (("column", columns), ("slot", slots), ("offset", offsets)):
            print(f"inline constexpr int {name}[] = {{" + ", ".join(map(str, values)) + "};", file=stream)
        print("""inline int position(int a, int b) noexcept {
    for (int i = offset[a - deck::knownCount]; i < offset[a - deck::knownCount + 1]; ++i)
        if (column[i] == b)
            return slot[i];
    return -1;
}
""", file=stream)
        self.emit_factor(stream)
        self.emit_solve(stream)
        self.emit_linear(stream, resistors, capacitors)
        print("}", file=stream)

    def emit_linear(self, stream, resistors, capacitors):
        # Parallel R/C stamps can share one edge conductance in the residual.
        edges = {}
        for a, b, conductance, mask in resistors:
            key = tuple(sorted((a, b)))
            mode_g, cap = edges.get(key, ([0.0, 0.0, 0.0], 0.0))
            for mode in range(3):
                if mask & (1 << mode):
                    mode_g[mode] += conductance
            edges[key] = mode_g, cap
        for a, b, cap in capacitors:
            key = tuple(sorted((a, b)))
            mode_g, previous = edges.get(key, ([0.0, 0.0, 0.0], 0.0))
            edges[key] = mode_g, previous + cap

        valid = [(pair, values) for pair, values in edges.items()
                 if pair[0] != pair[1] and pair[1] >= self.fixed]
        print(f"inline constexpr int linearCount = {len(valid)};", file=stream)
        print("inline constexpr double linearResistors[linearCount][3] = {", file=stream)
        for _, (gs, _) in valid:
            print("    {" + ", ".join(format(g, ".17g") for g in gs) + "},", file=stream)
        print("};", file=stream)
        print("inline constexpr double linearCaps[linearCount] = {", file=stream)
        for _, (_, cap) in valid:
            print(f"    {cap:.17g},", file=stream)
        print("};", file=stream)
        print("inline void linearResidual(double* f, const double* x, const double* y) noexcept {",
              file=stream)
        for node in range(self.fixed, len(self.rows)):
            print(f"    f[{self.rows[node]}] = 1e-12 * x[{node}];", file=stream)
        for i, ((a, b), _) in enumerate(valid):
            print(f"    {{ const double value = y[{i}] * (x[{a}] - x[{b}]);", file=stream)
            if self.rows[a] >= 0:
                print(f"      f[{self.rows[a]}] += value;", file=stream)
            print(f"      f[{self.rows[b]}] -= value; }}", file=stream)
        print("}", file=stream)
        print("inline void linearCharge(double* q, const double* x) noexcept {", file=stream)
        for (a, b), (_, cap) in valid:
            if cap == 0.0:
                continue
            print(f"    {{ const double value = {cap:.17g} * (x[{a}] - x[{b}]);", file=stream)
            if self.rows[a] >= 0:
                print(f"      q[{self.rows[a]}] += value;", file=stream)
            print(f"      q[{self.rows[b]}] -= value; }}", file=stream)
        print("}", file=stream)

    def emit_factor(self, stream):
        if self.batch:
            self.emit_band_factor(stream)
        print("inline bool factor(double* a) noexcept {", file=stream)
        group = None
        for pivot, neighbors in self.pivots:
            if self.sections[pivot] != group:
                group = self.sections[pivot]
                if group == "band1" and self.batch:
                    print("#if defined(__AVX__) || defined(__AVX2__)", file=stream)
                    print("    if (!factorBands(a)) return false;", file=stream)
                    print("#else", file=stream)
                if group == "output" and self.batch:
                    print("#endif", file=stream)
                print(f"    // Eliminate {group} and accumulate its port admittance.", file=stream)
            diag = self.slots[pivot, pivot]
            print(f"    {{ const double p = a[{diag}];", file=stream)
            print("      if (!std::isfinite(p) || std::abs(p) < 1e-18) return false;", file=stream)
            print(f"      a[{diag}] = 1.0 / p;", file=stream)
            if neighbors:
                print(f"      const double inverse = a[{diag}];", file=stream)
            for row in neighbors:
                lower = self.slots[row, pivot]
                print(f"      {{ const double m = a[{lower}] *= inverse;", file=stream)
                for column in neighbors:
                    print(f"        a[{self.slots[row, column]}] -= m * a[{self.slots[pivot, column]}];",
                          file=stream)
                print("      }", file=stream)
            print("    }", file=stream)
        print("    return true;\n}", file=stream)

    def emit_band_factor(self, stream):
        print("#if defined(__AVX__) || defined(__AVX2__)", file=stream)
        print("inline bool factorBands(double* a) noexcept {", file=stream)
        print(f"    alignas(32) double coupling[{4 * len(self.port_updates)}]{{}};", file=stream)
        print("""    const auto one = _mm256_set1_pd(1.0);
    const auto minimum = _mm256_set1_pd(1e-18);
    const auto maximum = _mm256_set1_pd(std::numeric_limits<double>::max());
    const auto sign = _mm256_set1_pd(-0.0);""", file=stream)
        for pivot, neighbors in self.batch:
            diag = self.band_address(pivot, pivot)
            print(f"    {{ const auto p = _mm256_loadu_pd({diag});", file=stream)
            print("""      const auto magnitude = _mm256_andnot_pd(sign, p);
      const auto valid = _mm256_and_pd(_mm256_cmp_pd(magnitude, minimum, _CMP_GE_OQ),
                                       _mm256_cmp_pd(magnitude, maximum, _CMP_LE_OQ));
      if (_mm256_movemask_pd(valid) != 15) return false;
      const auto inverse = _mm256_div_pd(one, p);""", file=stream)
            print(f"      _mm256_storeu_pd({diag}, inverse);", file=stream)
            for row in neighbors:
                lower = self.band_address(row, pivot)
                print(f"      {{ const auto m = _mm256_mul_pd(_mm256_loadu_pd({lower}), inverse);",
                      file=stream)
                print(f"        _mm256_storeu_pd({lower}, m);", file=stream)
                for column in neighbors:
                    target = self.band_address(row, column)
                    source = self.band_address(pivot, column)
                    print(f"        _mm256_storeu_pd({target}, _mm256_sub_pd(_mm256_loadu_pd({target}),"
                          f" _mm256_mul_pd(m, _mm256_loadu_pd({source}))));", file=stream)
                print("      }", file=stream)
            print("    }", file=stream)
        # Each local Schur contribution has a private copy of the boundary.
        # Reduce after all four bands have been eliminated.
        for lane, nodes in enumerate(self.band_nodes):
            for (a, b), index in self.port_updates.items():
                print(f"    a[{self.slots[nodes[a], nodes[b]]}] += coupling[{4 * index + lane}];",
                      file=stream)
        print("    return true;\n}\n#endif", file=stream)

    def band_rhs(self, role):
        row = self.rows[self.band_nodes[0][role]]
        assert all(self.rows[nodes[role]] == row + lane
                   for lane, nodes in enumerate(self.band_nodes))
        return f"rhs + {row}"

    def emit_band_solve(self, stream):
        print("#if defined(__AVX__) || defined(__AVX2__)", file=stream)
        split = len(self.band_nodes[0]) - 2
        print("inline void forwardBands(const double* a, double* rhs) noexcept {", file=stream)
        for port in range(split, split + 2):
            print(f"    auto link{port} = _mm256_setzero_pd();", file=stream)
        for pivot, neighbors in self.batch:
            if not neighbors:
                continue
            print(f"    {{ const auto p = _mm256_loadu_pd({self.band_rhs(pivot)});", file=stream)
            for row in neighbors:
                multiplier = f"_mm256_loadu_pd({self.band_address(row, pivot)})"
                if row < split:
                    target = self.band_rhs(row)
                    print(f"      _mm256_storeu_pd({target}, _mm256_sub_pd(_mm256_loadu_pd({target}),"
                          f" _mm256_mul_pd({multiplier}, p)));", file=stream)
                else:
                    print(f"      link{row} = _mm256_sub_pd(link{row}, _mm256_mul_pd({multiplier}, p));",
                          file=stream)
            print("    }", file=stream)
        print("    alignas(32) double updates[4];", file=stream)
        for port in range(split, split + 2):
            print(f"    _mm256_store_pd(updates, link{port});", file=stream)
            for lane, nodes in enumerate(self.band_nodes):
                print(f"    rhs[{self.rows[nodes[port]]}] += updates[{lane}];", file=stream)
        print("}", file=stream)
        print("inline void backwardBands(const double* a, double* rhs) noexcept {", file=stream)
        for port in range(split, split + 2):
            values = ", ".join(f"rhs[{self.rows[nodes[port]]}]" for nodes in reversed(self.band_nodes))
            print(f"    const auto link{port} = _mm256_set_pd({values});", file=stream)
        for pivot, neighbors in reversed(self.batch):
            target = self.band_rhs(pivot)
            print(f"    {{ auto value = _mm256_loadu_pd({target});", file=stream)
            for column in neighbors:
                x = f"_mm256_loadu_pd({self.band_rhs(column)})" if column < split else f"link{column}"
                a_slot = f"_mm256_loadu_pd({self.band_address(pivot, column)})"
                print(f"      value = _mm256_sub_pd(value, _mm256_mul_pd({a_slot}, {x}));", file=stream)
            print(f"      _mm256_storeu_pd({target}, _mm256_mul_pd(value,"
                  f" _mm256_loadu_pd({self.band_address(pivot, pivot)}))); }}", file=stream)
        print("}\n#endif", file=stream)

    def emit_solve(self, stream):
        if self.batch:
            self.emit_band_solve(stream)
        print("inline void solve(const double* a, double* rhs) noexcept {", file=stream)
        section = None
        for pivot, neighbors in self.pivots:
            if self.sections[pivot] != section:
                section = self.sections[pivot]
                if section == "band1" and self.batch:
                    print("#if defined(__AVX__) || defined(__AVX2__)\n    forwardBands(a, rhs);\n#else",
                          file=stream)
                if section == "output" and self.batch:
                    print("#endif", file=stream)
            if not neighbors:
                continue
            print(f"    {{ const double p = rhs[{self.rows[pivot]}];", file=stream)
            for row in neighbors:
                print(f"      rhs[{self.rows[row]}] -= a[{self.slots[row, pivot]}] * p;", file=stream)
            print("    }", file=stream)
        section = None
        for pivot, neighbors in reversed(self.pivots):
            if self.sections[pivot] != section:
                section = self.sections[pivot]
                if section == "band4" and self.batch:
                    print("#if defined(__AVX__) || defined(__AVX2__)\n    backwardBands(a, rhs);\n#else",
                          file=stream)
                if section == "input" and self.batch:
                    print("#endif", file=stream)
            row = self.rows[pivot]
            for column in neighbors:
                print(f"    rhs[{row}] -= a[{self.slots[pivot, column]}] * rhs[{self.rows[column]}];",
                      file=stream)
            print(f"    rhs[{row}] *= a[{self.slots[pivot, pivot]}];", file=stream)
        print("}", file=stream)
