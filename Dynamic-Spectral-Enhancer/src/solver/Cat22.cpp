#include "Cat22.h"
#include "Devices.h"


#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numbers>
#include <span>
#include <type_traits>
#include <utility>
#include <vector>

#if defined(__AVX__) || defined(__AVX2__)
#include <immintrin.h>
#endif

#include "Cat22Deck.h"

namespace dse {
namespace {

constexpr double infinity = std::numeric_limits<double>::infinity();
constexpr int width = deck::nodeCount - deck::knownCount;
using NodeVector = std::array<double, deck::nodeCount>;
using EquationVector = std::array<double, width>;

#ifdef DSE_FIXED_SCHEDULE
struct SparseLU {
    static constexpr const auto& row = schedule::row;
    static constexpr int entries = schedule::entries;

    static int position(int a, int b) noexcept { return schedule::position(a, b); }
    static bool factor(std::span<double> matrix) noexcept { return schedule::factor(matrix.data()); }
    static void solve(std::span<const double> matrix, EquationVector& rhs) noexcept {
        schedule::solve(matrix.data(), rhs.data());
    }
};
#else
struct SparseLU {
    struct Update { int destination, source; };
    struct Elimination { int diagonal, firstUpdate, lastUpdate; };
    struct Lower { int index, row; };
    struct Upper { int index, column; };

    std::array<int, deck::nodeCount> row{};
    std::array<std::array<int, width>, width> slot{};
    std::array<int, width> diagonal{};
    std::array<int, width + 1> lowerStart{}, upperStart{};
    std::vector<Lower> lower;
    std::vector<Upper> upper;
    std::vector<Update> updates;
    std::vector<Elimination> eliminations;
    int entries{};

    SparseLU() {
        std::array<std::array<bool, width>, width> graph{};
        auto edge = [&graph](int a, int b) {
            a -= deck::knownCount;
            b -= deck::knownCount;
            if (a >= 0 && b >= 0)
                graph[a][b] = graph[b][a] = true;
        };
        auto triangle = [&edge](int a, int b, int c) {
            edge(a, b);
            edge(a, c);
            edge(b, c);
        };
        for (const auto& r : deck::resistors)
            edge(r.a, r.b);
        for (const auto& c : deck::capacitors)
            edge(c.a, c.b);
        for (const auto& q : deck::bjts)
            triangle(q.c, q.b, q.e);
        for (const auto& j : deck::fets)
            triangle(j.d, j.g, j.s);
        for (const auto& d : deck::diodes)
            edge(d.p, d.n);

        row.fill(-1);
        std::array<bool, width> used{};
        std::array<int, width> neighbors{};
        for (int step = 0; step < width; ++step) {
            int pivot = -1, best = width + 1;
            for (int i = 0; i < width; ++i) {
                if (used[i])
                    continue;
                int degree = 0;
                for (int j = 0; j < width; ++j)
                    degree += !used[j] && graph[i][j];
                if (degree < best) {
                    best = degree;
                    pivot = i;
                }
            }
            row[pivot + deck::knownCount] = step;
            used[pivot] = true;
            graph[pivot][pivot] = true;
            int count = 0;
            for (int i = 0; i < width; ++i)
                if (!used[i] && graph[i][pivot])
                    neighbors[count++] = i;
            for (int i = 0; i < count; ++i)
                for (int j = i + 1; j < count; ++j)
                    graph[neighbors[i]][neighbors[j]] = graph[neighbors[j]][neighbors[i]] = true;
        }
        for (auto& slots : slot)
            slots.fill(-1);
        for (int i = 0; i < width; ++i)
            for (int j = 0; j < width; ++j)
                if (graph[i][j])
                    slot[row[i + deck::knownCount]][row[j + deck::knownCount]] = entries++;
        for (int k = 0; k < width; ++k) {
            diagonal[k] = slot[k][k];
            lowerStart[k] = static_cast<int>(lower.size());
            upperStart[k] = static_cast<int>(upper.size());
            for (int j = k + 1; j < width; ++j)
                if (slot[k][j] >= 0)
                    upper.push_back({slot[k][j], j});
            for (int i = k + 1; i < width; ++i) {
                if (slot[i][k] < 0)
                    continue;
                const int first = static_cast<int>(updates.size());
                for (int j = k + 1; j < width; ++j)
                    if (slot[k][j] >= 0)
                        updates.push_back({slot[i][j], slot[k][j]});
                eliminations.push_back({slot[i][k], first, static_cast<int>(updates.size())});
                lower.push_back({slot[i][k], i});
            }
        }
        lowerStart.back() = static_cast<int>(lower.size());
        upperStart.back() = static_cast<int>(upper.size());
    }

    int position(int a, int b) const noexcept { return slot[row[a]][row[b]]; }

    bool factor(std::span<double> a) const noexcept {
        for (int k = 0; k < width; ++k) {
            const double pivot = a[diagonal[k]];
            if (!std::isfinite(pivot) || std::abs(pivot) < 1e-18)
                return false;
            const double inverse = 1.0 / pivot;
            a[diagonal[k]] = inverse;
            for (int i = lowerStart[k]; i < lowerStart[k + 1]; ++i) {
                const auto& elimination = eliminations[i];
                a[elimination.diagonal] *= inverse;
                const double multiplier = a[elimination.diagonal];
                for (int j = elimination.firstUpdate; j < elimination.lastUpdate; ++j) {
                    const auto& operation = updates[j];
                    a[operation.destination] -= multiplier * a[operation.source];
                }
            }
        }
        return true;
    }

    void solve(std::span<const double> a, EquationVector& rhs) const noexcept {
        for (int i = 0; i < width; ++i) {
            const double pivot = rhs[i];
            for (int j = lowerStart[i]; j < lowerStart[i + 1]; ++j)
                rhs[lower[j].row] -= a[lower[j].index] * pivot;
        }
        for (int i = width - 1; i >= 0; --i) {
            for (int j = upperStart[i]; j < upperStart[i + 1]; ++j)
                rhs[i] -= a[upper[j].index] * rhs[upper[j].column];
            rhs[i] *= a[diagonal[i]];
        }
    }
};

#endif

const SparseLU& topology() {
    static const SparseLU matrix;
    return matrix;
}

}

struct Cat22::State {
    struct BranchStamp {
        int a, b;
        // Slot 0 is an accumulator for terms involving a fixed-voltage node.
        std::array<int, 6> jacobian;
    };
    struct DeviceStamps { BranchStamp through, firstJunction, secondJunction; };

    const SparseLU& lu = topology();
    NodeVector x{};
    EquationVector f{}, q{}, previousQ{}, capacitorCurrent{}, rhs{};
    std::array<DeviceStamps, std::size(deck::bjts)> bjtStamps{};
    std::array<DeviceStamps, std::size(deck::fets)> fetStamps{};
    std::array<BranchStamp, std::size(deck::diodes)> diodeStamps{};
    std::vector<double> staticMatrix = std::vector<double>(lu.entries + 1);
    std::vector<double> matrix = std::vector<double>(lu.entries + 1);
    double alpha{};
    bool factorValid{};
#ifdef DSE_FIXED_SCHEDULE
    std::array<double, schedule::linearCount> edgeAdmittance{};
#endif
    unsigned factorCount{};
    EquationVector inputDerivative{};
    EquationVector lastResidual{};
    int modeMask{};
    unsigned failed{}, iterationCount{};

    State() {
        for (std::size_t i = 0; i < bjtStamps.size(); ++i) {
            const auto [c, b, e, model] = deck::bjts[i];
            bjtStamps[i] = {mapBranch(c, e, b, c, e), mapBranch(b, e, b, c, e),
                            mapBranch(b, c, b, c, e)};
        }
        for (std::size_t i = 0; i < fetStamps.size(); ++i) {
            const auto [d, g, s, model] = deck::fets[i];
            fetStamps[i] = {mapBranch(d, s, g, d, s), mapBranch(g, s, g, d, s),
                           mapBranch(g, d, g, d, s)};
        }
        for (std::size_t i = 0; i < diodeStamps.size(); ++i) {
            const auto [p, n, model] = deck::diodes[i];
            diodeStamps[i] = mapBranch(p, n, p, n, n);
        }
    }

    BranchStamp mapBranch(int a, int b, int left, int right, int reference) const noexcept {
        auto index = [this](int out, int in) {
            if (lu.row[out] < 0 || lu.row[in] < 0)
                return 0;
            return lu.position(out, in) + 1;
        };
        return {lu.row[a], lu.row[b], {index(a, left), index(a, right), index(a, reference),
                                       index(b, left), index(b, right), index(b, reference)}};
    }

    void deriv(std::vector<double>& target, int row, int column, double value) const noexcept {
        if (lu.row[row] >= 0 && lu.row[column] >= 0)
            target[lu.position(row, column) + 1] += value;
    }

    void connect(std::vector<double>& target, int a, int b, double value) const noexcept {
        deriv(target, a, a, value);
        deriv(target, b, b, value);
        deriv(target, a, b, -value);
        deriv(target, b, a, -value);
    }

    void current(EquationVector& target, int a, int b, double value) const noexcept {
        if (lu.row[a] >= 0)
            target[lu.row[a]] += value;
        if (lu.row[b] >= 0)
            target[lu.row[b]] -= value;
    }

    template<bool stampJacobian, class Number>
    void branch(const BranchStamp& stamp, Number charge, Number conduction) noexcept {
        if (stamp.a >= 0) {
            f[stamp.a] += device::valueOf(conduction);
            q[stamp.a] += device::valueOf(charge);
        }
        if (stamp.b >= 0) {
            f[stamp.b] -= device::valueOf(conduction);
            q[stamp.b] -= device::valueOf(charge);
        }
        if constexpr (stampJacobian) {
            const double dx = conduction.x + alpha * charge.x;
            const double dy = conduction.y + alpha * charge.y;
            const auto& index = stamp.jacobian;
            matrix[index[0]] += dx;
            matrix[index[1]] += dy;
            matrix[index[2]] -= dx + dy;
            matrix[index[3]] -= dx;
            matrix[index[4]] -= dy;
            matrix[index[5]] += dx + dy;
        }
    }

    void buildStatic() noexcept {
        factorValid = false;
        inputDerivative.fill(0.0);
        std::fill(staticMatrix.begin(), staticMatrix.end(), 0.0);
        for (int i = deck::knownCount; i < deck::nodeCount; ++i)
            deriv(staticMatrix, i, i, 1e-12);
        for (const auto& r : deck::resistors) {
            if ((r.mask & modeMask) == 0)
                continue;
            connect(staticMatrix, r.a, r.b, r.g);
            if (r.a == 1 && lu.row[r.b] >= 0)
                inputDerivative[lu.row[r.b]] += r.g;
            if (r.b == 1 && lu.row[r.a] >= 0)
                inputDerivative[lu.row[r.a]] += r.g;
        }
        for (const auto& c : deck::capacitors)
            connect(staticMatrix, c.a, c.b, alpha * c.c);
#ifdef DSE_FIXED_SCHEDULE
        const int mode = modeMask == 1 ? 0 : modeMask == 2 ? 1 : 2;
        for (int i = 0; i < schedule::linearCount; ++i)
            edgeAdmittance[i] = schedule::linearResistors[i][mode] + alpha * schedule::linearCaps[i];
#endif
    }

    template<bool stampJacobian>
    void load() noexcept {
        if constexpr (stampJacobian)
            std::copy(staticMatrix.begin(), staticMatrix.end(), matrix.begin());
        q.fill(0.0);
#ifdef DSE_FIXED_SCHEDULE
        schedule::linearResidual(f.data(), x.data(), edgeAdmittance.data());
#else
        f.fill(0.0);
        for (int i = deck::knownCount; i < deck::nodeCount; ++i)
            f[lu.row[i]] += 1e-12 * x[i];
        for (const auto& r : deck::resistors)
            if ((r.mask & modeMask) != 0)
                current(f, r.a, r.b, r.g * (x[r.a] - x[r.b]));
        for (const auto& c : deck::capacitors)
            current(q, c.a, c.b, c.c * (x[c.a] - x[c.b]));
#endif

        using Number = std::conditional_t<stampJacobian, device::Jet, double>;
        auto variable = [](double voltage, double dx, double dy) -> Number {
            if constexpr (stampJacobian)
                return device::Jet(voltage, dx, dy);
            else
                return voltage;
        };
        for (std::size_t i = 0; i < bjtStamps.size(); ++i) {
            const auto& item = deck::bjts[i];
            const auto& stamps = bjtStamps[i];
            const auto& m = item.model;
            const int c = item.c, b = item.b, e = item.e;
            const Number vbe = m.polarity * variable(x[b] - x[e], 1, 0);
            const Number vbc = m.polarity * variable(x[b] - x[c], 1, -1);
            // Independent coordinates Vbe and Vce, with emitter as reference.
            const auto result = device::bipolar(m, vbe, vbc);
            branch<stampJacobian>(stamps.through, Number(0.0), m.polarity * result.ce);
            branch<stampJacobian>(stamps.firstJunction, m.polarity * result.qe, m.polarity * result.be);
            branch<stampJacobian>(stamps.secondJunction, m.polarity * result.qc, m.polarity * result.bc);
        }
        for (std::size_t i = 0; i < fetStamps.size(); ++i) {
            const auto& item = deck::fets[i];
            const auto& stamps = fetStamps[i];
            const int d = item.d, g = item.g, s = item.s;
            const auto result = device::fieldEffect(item.model, variable(x[g] - x[s], 1, 0),
                                                     variable(x[g] - x[d], 1, -1));
            branch<stampJacobian>(stamps.through, Number(0.0), result.ds);
            branch<stampJacobian>(stamps.firstJunction, result.qs, result.gs);
            branch<stampJacobian>(stamps.secondJunction, result.qd, result.gd);
        }
        for (std::size_t i = 0; i < diodeStamps.size(); ++i) {
            const auto& item = deck::diodes[i];
            const int p = item.p, n = item.n;
            const auto result = device::diode(item.model, variable(x[p] - x[n], 1, 0));
            branch<stampJacobian>(diodeStamps[i], result.charge, result.current);
        }

        for (int i = 0; i < width; ++i)
            f[i] += alpha * (q[i] - previousQ[i]) - capacitorCurrent[i];
    }

    double residual(bool stampJacobian) noexcept {
        ++iterationCount;
        if (stampJacobian)
            load<true>();
        else
            load<false>();
        double error = 0.0;
        for (int row = 0; row < width; ++row) {
            if (!std::isfinite(f[row]))
                return infinity;
            error = std::max(error, std::abs(f[row]));
            rhs[row] = -f[row];
        }
        return error;
    }

    bool factor() noexcept {
        ++factorCount;
        factorValid = lu.factor(std::span(matrix).subspan(1));
        return factorValid;
    }

    double solveStep() noexcept {
        lu.solve(std::span(matrix).subspan(1), rhs);
        double distance = 0.0;
        for (double correction : rhs) {
            if (!std::isfinite(correction))
                return infinity;
            distance = std::max(distance, std::abs(correction));
        }
        const double scale = std::min(1.0, 0.35 / std::max(distance, 1e-30));
        for (int i = deck::knownCount; i < deck::nodeCount; ++i)
            x[i] += scale * rhs[lu.row[i]];
        return distance;
    }

    bool newton(int maximum, bool refresh) noexcept {
        // Reuse a factored Jacobian while the current residual contracts.
        // The accepted residual is evaluated with the nonlinear equations
        // regardless of whether a new Jacobian was required.
        double previousError = infinity;
        constexpr double tolerance = 2e-9;
        for (int iteration = 0; iteration < maximum; ++iteration) {
            double error = residual(refresh);
            if (!std::isfinite(error)) {
                factorValid = false;
                return false;
            }
            if (error < tolerance) {
#ifdef DSE_FIXED_SCHEDULE
                schedule::linearCharge(q.data(), x.data());
#endif
                if (refresh)
                    factorValid = false; // load overwrote the factored matrix
                return true;
            }

            if (!refresh && (error > previousError * 0.35 || (iteration >= 2 && error > 1e-6))) {
                error = residual(true);
                refresh = true;
            }
            if (refresh && !factor())
                return false;
            const double distance = solveStep();
            if (!std::isfinite(distance)) {
                factorValid = false;
                return false;
            }
            refresh = distance > 0.015 || alpha == 0.0;
            previousError = error;
        }
        factorValid = false;
        return false;
    }

    // The source voltage is connected to the unknown network through its
    // resistive drive only. Then at the old solution the next RHS follows
    // directly from the accepted residual and trapezoidal history.
    static constexpr bool canPredict = [] {
        for (const auto& c : deck::capacitors)
            if (c.a == 1 || c.b == 1)
                return false;
        for (const auto& q : deck::bjts)
            if (q.c == 1 || q.b == 1 || q.e == 1)
                return false;
        for (const auto& j : deck::fets)
            if (j.d == 1 || j.g == 1 || j.s == 1)
                return false;
        for (const auto& d : deck::diodes)
            if (d.p == 1 || d.n == 1)
                return false;
        return true;
    }();

    bool prepare(double rate, Mode mode, double prewarpHz) noexcept {
        if (rate <= 0.0 || !std::isfinite(rate) || !std::isfinite(prewarpHz) ||
            prewarpHz < 0.0 || prewarpHz >= rate / 2.0)
            return false;
        const int selection = static_cast<int>(mode);
        if (selection < 0 || selection >= 3)
            return false;
        std::copy_n(deck::dc[selection], deck::nodeCount, x.begin());
        modeMask = 1 << selection;
        failed = 0;
        iterationCount = 0;
        alpha = 0.0;
        previousQ.fill(0.0);
        capacitorCurrent.fill(0.0);
        buildStatic();
        if (!newton(80, true))
            return false;
        previousQ = q;
        const double angle = std::numbers::pi * prewarpHz / rate;
        alpha = angle > 0.0 ? 2.0 * rate * angle / std::tan(angle) : 2.0 * rate;
        buildStatic();
        iterationCount = factorCount = 0;
        return true;
    }

    bool advance(double input) noexcept {
        const double change = input - x[1];
        x[1] = input;
        bool refresh = !factorValid;
        if (canPredict && factorValid) {
            // At the old state: Fnew = Fold - 2 Icap - Gsrc * change.
            for (int i = 0; i < width; ++i)
                rhs[i] = 2.0 * capacitorCurrent[i] - lastResidual[i] + inputDerivative[i] * change;
            refresh = solveStep() > 0.015;
        }
        if (!newton(14, refresh))
            return false;
        lastResidual = f;
        for (int i = 0; i < width; ++i)
            capacitorCurrent[i] = alpha * (q[i] - previousQ[i]) - capacitorCurrent[i];
        previousQ = q;
        return true;
    }

    double tick(double input) noexcept {
        const NodeVector before = x;
        if (!advance(input)) {
            // Recover from a rejected timestep with bounded subdivision.
            // Retry from the same accepted state each time. Physical charge
            // and displacement current carry across a change in timestep.
            const auto charge = previousQ;
            const auto currentState = capacitorCurrent;
            const double nominal = alpha;
            bool accepted = false;
            for (int parts : {2, 4, 8}) {
                x = before;
                previousQ = charge;
                capacitorCurrent = currentState;
                alpha = nominal * parts;
                buildStatic();
                accepted = true;
                for (int step = 1; step <= parts; ++step) {
                    const double fraction = static_cast<double>(step) / parts;
                    if (!advance(std::lerp(before[1], input, fraction))) {
                        accepted = false;
                        break;
                    }
                }
                if (accepted)
                    break;
            }
            alpha = nominal;
            buildStatic();
            if (!accepted) {
                x = before;
                previousQ = charge;
                capacitorCurrent = currentState;
                ++failed;
            }
        }
        return 2.0 * x[deck::output];
    }
};

Cat22::Cat22() : state(std::make_unique<State>()) {}
Cat22::~Cat22() = default;
Cat22::Cat22(Cat22&&) noexcept = default;
Cat22& Cat22::operator=(Cat22&&) noexcept = default;
bool Cat22::prepare(double rate, Mode mode, double prewarpHz) {
    return state->prepare(rate, mode, prewarpHz);
}
double Cat22::tick(double input) noexcept { return state->tick(input); }
double Cat22::moduleInput() const noexcept { return state->x[deck::input]; }
double Cat22::moduleOutput() const noexcept { return state->x[deck::pin4]; }
unsigned Cat22::failures() const noexcept { return state->failed; }
unsigned Cat22::iterations() const noexcept { return state->iterationCount; }
unsigned Cat22::factorizations() const noexcept { return state->factorCount; }

std::array<double, 4> Cat22::bandCurrents() const noexcept {
    constexpr std::array conductance{1.0 / 11000, 1.0 / 11300, 1.0 / 8870, 1.0 / 9530};
    constexpr std::array masks{5, 5, 3, 3};
    std::array<double, 4> currents{};
    for (int i = 0; i < 4; ++i)
        if ((state->modeMask & masks[i]) != 0)
            currents[i] = conductance[i] * (state->x[deck::bandOutputs[i]] - state->x[deck::mix]);
    return currents;
}

}
