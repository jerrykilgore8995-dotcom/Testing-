#include "Circuit.h"
#include <algorithm>
#include <cmath>

namespace m62v
{
namespace
{
constexpr double supply = 9.0;
constexpr double thermal = 0.025852;
constexpr double ratio = 10.0;
constexpr double pot = 50000.0;
constexpr double highWindingOhms = 850.0;
constexpr double referredLowWindingOhms = 300.0;
constexpr double coreLossOhms = 93000.0;
// Fit the published Figure 1A input sensitivity while keeping the
// emitter and transformer loading of the reference circuit.
constexpr double inputSensitivity = 0.674;
constexpr double farSelectorOhms = 900.0;

double junctionExp(double x)
{
    constexpr double limit = 33.0;
    constexpr double atLimit = 214643579785916.06;
    if (x < -45.0) return 0.0;
    return x < limit ? std::exp(x) : atLimit * (1.0 + x - limit);
}
}

double Circuit::rmsAtFullScale(double dbu) noexcept
{
    return std::sqrt(0.6) * std::pow(10.0, dbu / 20.0);
}

double Circuit::potFraction(double dial)
{
    return std::expm1(std::log(81.0) * std::clamp(dial, 0.0, 10.0) / 10.0) / 80.0;
}

void Circuit::setInputLevel(double dial)
{
    if (dial == currentDial) return;
    currentDial = dial;
    const double fraction = potFraction(dial);
    potTop = 1.0 / std::max(1.0, pot * (1.0 - fraction));
    potBottom = 1.0 / std::max(1.0, pot * fraction);
}

void Circuit::setDistance(int position)
{
    port.distance = std::clamp(position, 0, 2);
}

void Circuit::conductance(Matrix& m, Node a, Node b, double g)
{
    if (a != ground) m[a][a] += g;
    if (b != ground) m[b][b] += g;
    if (a != ground && b != ground)
    {
        m[a][b] -= g;
        m[b][a] -= g;
    }
}

void Circuit::resistor(Node a, Node b, double value)
{
    conductance(linear, a, b, 1.0 / value);
}

void Circuit::cap(Node a, Node b, double value)
{
    capacitors[capCount++] = {a, b, value};
}

void Circuit::inductor(Node a, Node b, double value, double resistance)
{
    inductors[indCount++] = {a, b, value, 0.0, resistance};
}

double Circuit::voltage(Node n) const
{
    return n == ground ? 0.0 : x[n];
}

void Circuit::current(Node a, Node b, double value)
{
    if (a != ground) rhs[a] -= value;
    if (b != ground) rhs[b] += value;
}

void Circuit::jacobian(Node a, Node b, Node w, double derivative)
{
    if (w == ground) return;
    if (a != ground) matrix[a][w] += derivative;
    if (b != ground) matrix[b][w] -= derivative;
}

void Circuit::prepare(double sampleRate, Port configuration)
{
    port = configuration;
    dt = 1.0 / sampleRate;
    linear = {};
    bias = {};
    x = {};
    capCount = indCount = 0;
    rejected = 0;
    setInputLevel(10.0);

    // Winding values are small-signal estimates referred to the high side.
    // The documented low/high voltage ratio is 1:10.
    if (port.lowInput)
    {
        inputConductance = 1.0 / (port.sourceOhms * ratio * ratio + referredLowWindingOhms);
        resistor(coilIn, ground, coreLossOhms);
        inductor(coilIn, ground, 240.0, 0.0);
        inductor(coilIn, input, 0.012, highWindingOhms);
        cap(input, ground, 35e-12);
    }
    else
    {
        inputConductance = 1.0 / std::max(port.sourceOhms, 1.0);
        resistor(coilIn, input, 1.0);
    }
    conductance(linear, coilIn, ground, inputConductance);

    resistor(wiper, coupling, 33000.0);
    cap(coupling, drain, 0.1e-6);
    resistor(drain, source, 330000.0);
    cap(drain, base1, 0.01e-6);
    resistor(gate, control, 1e6);
    cap(source, ground, 10e-6);
    resistor(source, railB, 33000.0);
    resistor(source, ground, 120000.0);
    resistor(base1, collector12, 2.7e6);
    resistor(collector12, railB, 3300.0);
    resistor(emitter1, emitter2, 100000.0);
    resistor(emitter2, base1, 1e6);
    cap(emitter2, base1, 680e-12);
    resistor(emitter2, ground, 4700.0);
    cap(emitter2, attenuator, 2e-6);
    resistor(attenuator, output, 3300.0);

    resistor(distanceNode, ground, 22000.0);
    resistor(distanceNode, detectorIn, 4700.0);
    cap(detectorIn, base3, 2e-6);
    resistor(base3, collector3, 470000.0);
    resistor(base3, emitter3, 120000.0);
    cap(base3, emitter3, 1e-9);
    resistor(collector3, railB, 22000.0);
    resistor(emitter3, ground, 330.0);
    cap(collector3, base4, 2e-6);
    resistor(base4, collector4, 1e6);
    resistor(base4, emitter4, 220000.0);
    resistor(emitter4, ground, 680.0);
    cap(collector4, base5, 2e-6);
    resistor(base5, ground, 180000.0);
    resistor(emitter5, ground, 10000.0);
    cap(collector5, base6, 2e-6);
    cap(emitter5, base7, 2e-6);
    // Detector calibration for the substituted PNPs and Q9 model.
    // Precharge to just below Q9 conduction; the full-wave circuit still
    // charges the capacitor and the resistor still sets its decay.
    constexpr double detectorBias = 3.07;
    constexpr double detectorLeakage = 2.7e6;
    resistor(control, ground, detectorLeakage);
    bias[control] += detectorBias / detectorLeakage;
    cap(control, ground, 0.10e-6);

    auto supplyResistor = [this](Node node, double ohms)
    {
        resistor(node, ground, ohms);
        bias[node] += supply / ohms;
    };
    supplyResistor(railB, 2200.0);
    cap(railB, ground, 100e-6);
    supplyResistor(collector4, 22000.0);
    supplyResistor(base5, 470000.0);
    supplyResistor(collector5, 10000.0);
    supplyResistor(base6, 47000.0);
    supplyResistor(base7, 47000.0);
    supplyResistor(emitter6, 39.0);
    supplyResistor(emitter7, 39.0);

    cap(collector4, base8, 2e-6);
    resistor(collector8, base8, 680000.0);
    resistor(base8, emitter8, 150000.0);
    resistor(emitter8, ground, 2200.0);
    supplyResistor(collector8, 10000.0);
    cap(collector8, aux, 5e-6);
    resistor(aux, ground, port.output == 2 ? port.loadOhms : 1e8);

    resistor(output, ground, coreLossOhms);
    inductor(output, ground, 240.0, highWindingOhms);
    inductor(output, coilOut, 0.012, port.output == 0 ? highWindingOhms + referredLowWindingOhms : 1.0);
    cap(output, ground, 35e-12);
    const double outputLoad = port.output == 0 ? port.loadOhms * ratio * ratio : port.loadOhms;
    resistor(coilOut, ground, port.output == 2 ? 1e8 : outputLoad);

    cap(gate, drain, 4.0e-12);
    cap(gate, source, 4.627e-12);
    for (int i = 0; i < size; ++i) linear[i][i] += 1e-12;
    for (std::size_t i = 0; i < indCount; ++i)
        inductorResistance[i] = inductors[i].pastI;
    updateCompanion();
    analyzePattern();
    for (int step = 1; step <= 36; ++step)
    {
        const auto dcBias = bias;
        for (auto& entry : bias) entry *= double(step) / 36.0;
        solve(0.0, true);
        bias = dcBias;
    }
    for (std::size_t i = 0; i < capCount; ++i)
        capacitors[i].pastV = voltage(capacitors[i].a) - voltage(capacitors[i].b);
    for (std::size_t i = 0; i < indCount; ++i)
    {
        auto& branch = inductors[i];
        const double resistance = branch.pastI;
        branch.pastV = voltage(branch.a) - voltage(branch.b);
        branch.pastI = branch.pastV / std::max(resistance, 0.01);

    }
}

void Circuit::updateCompanion()
{
    companion = linear;
    for (std::size_t i = 0; i < capCount; ++i)
    {
        const auto& cap = capacitors[i];
        conductance(companion, cap.a, cap.b, 2.0 * cap.value / dt);
    }
    for (std::size_t i = 0; i < indCount; ++i)
    {
        const auto& ind = inductors[i];
        const double xL = 2.0 * ind.value / dt;
        conductance(companion, ind.a, ind.b, 1.0 / (inductorResistance[i] + xL));
    }
}

void Circuit::network(bool dc)
{
    matrix = dc ? linear : companion;
    rhs = bias;
    conductance(matrix, input, wiper, potTop);
    conductance(matrix, wiper, ground, potBottom);
    conductance(matrix, attenuator, distanceNode, port.distance == 2 ? 1.0 / farSelectorOhms : 1.0 / 12000.0);
    if (port.distance == 0) conductance(matrix, distanceNode, ground, 1.0 / 5600.0);
    if (!dc)
    {
        for (std::size_t i = 0; i < capCount; ++i)
        {
            const auto& cap = capacitors[i];
            const double g = 2.0 * cap.value / dt;
            current(cap.a, cap.b, -g * cap.pastV - cap.pastI);
        }
    }
    for (std::size_t i = 0; i < indCount; ++i)
    {
        const auto& ind = inductors[i];
        const double r = inductorResistance[i];
        if (dc)
            conductance(matrix, ind.a, ind.b, 1.0 / std::max(r, 0.01));
        else
        {
            const double xL = 2.0 * ind.value / dt;
            current(ind.a, ind.b, (ind.pastV + (xL - r) * ind.pastI) / (r + xL));
        }
    }
}

void Circuit::bipolars()
{
    constexpr std::array<Bipolar, 8> devices{{
        {collector12, base1, emitter1, false}, {collector12, emitter1, emitter2, false},
        {collector3, base3, emitter3, false}, {collector4, base4, emitter4, false},
        {collector5, base5, emitter5, false}, {control, base6, emitter6, true},
        {control, base7, emitter7, true}, {collector8, base8, emitter8, false}
    }};
    for (const auto& q : devices)
    {
        const double polarity = q.pnp ? -1.0 : 1.0;
        const double is = q.pnp ? 1.41e-15 : 5.911e-15;
        const double bf = q.pnp ? 180.7 : 1122.0;
        const double br = q.pnp ? 4.98 : 1.271;
        const double vaf = q.pnp ? 18.7 : 62.37;
        const double ikf = q.pnp ? 0.080 : 0.01492;
        const double ise = q.pnp ? 0.0 : 5.911e-15;
        const double ne = q.pnp ? 1.5 : 1.394;
        const double vbe = polarity * (x[q.b] - x[q.e]);
        const double vbc = polarity * (x[q.b] - x[q.c]);
        const double ef = junctionExp(vbe / thermal);
        const double er = junctionExp(vbc / thermal);
        const double leak = ise == 0.0 ? 0.0 : ise * junctionExp(vbe / (thermal * ne));
        const double iF = is * (ef - 1.0), iR = is * (er - 1.0);
        const double gF = is * ef / thermal, gR = is * er / thermal;
        const double root = std::sqrt(1.0 + 4.0 * std::max(iF, 0.0) / ikf);
        const double highInjection = 2.0 / (1.0 + root);
        const double early = std::max(0.1, 1.0 - vbc / vaf);
        const double transport = (iF - iR) * early * highInjection;
        const double dHigh = -highInjection * highInjection * gF / (ikf * root);
        const double gTbe = early * (gF * highInjection + (iF - iR) * dHigh);
        const double gTbc = -gR * early * highInjection - (iF - iR) * highInjection / vaf;
        auto stamp = [&](Node a, Node b, double i, double gbe, double gbc)
        {
            current(a, b, polarity * (i - gbe * vbe - gbc * vbc));
            jacobian(a, b, q.b, gbe + gbc);
            jacobian(a, b, q.e, -gbe);
            jacobian(a, b, q.c, -gbc);
        };
        stamp(q.c, q.e, transport, gTbe, gTbc);
        stamp(q.b, q.e, iF / bf + leak - ise, gF / bf + leak / (thermal * ne), 0.0);
        stamp(q.b, q.c, iR / br, 0.0, gR / br);
    }
}

void Circuit::fet()
{
    constexpr double threshold = -2.882;
    constexpr double beta = 0.0004889;
    constexpr double lambda = 0.003167;
    const bool forwards = x[drain] >= x[source];
    const Node d = forwards ? drain : source;
    const Node s = forwards ? source : drain;
    const double vds = x[d] - x[s], vgs = x[gate] - x[s];
    const double over = std::max(0.0, vgs - threshold);
    const double v = std::min(over, vds);
    const double channel = beta * v * (2.0 * over - v);
    const double vmod = 1.0 + lambda * vds;
    const double id = channel * vmod;
    const double gd = 2.0 * beta * (over - v) * vmod + channel * lambda;
    const double gg = 2.0 * beta * v * vmod;
    conductance(matrix, d, s, gd);
    jacobian(d, s, gate, gg);
    jacobian(d, s, s, -gg);
    current(d, s, id - gd * vds - gg * vgs);
    for (const auto lead : {drain, source})
    {
        const double vj = x[gate] - x[lead];
        const double exp = junctionExp(vj / thermal);
        const double g = 181.3e-15 * exp / thermal;
        conductance(matrix, gate, lead, g);
        current(gate, lead, 181.3e-15 * (exp - 1.0) - g * vj);
    }
}

void Circuit::analyzePattern()
{
    network(false);
    bipolars();
    fet();
    auto mark = [this](Node a, Node b)
    {
        matrix[a][b] = matrix[b][a] = 1.0;
    };
    mark(drain, gate);
    mark(source, gate);
    mark(drain, source);
    nBelow = {};
    nRight = {};
    for (int i = 0; i < size; ++i)
    {
        for (int j = i + 1; j < size; ++j)
        {
            if (matrix[j][i] != 0.0) below[i][nBelow[i]++] = j;
            if (matrix[i][j] != 0.0) right[i][nRight[i]++] = j;
        }
        for (int j = 0; j < nBelow[i]; ++j)
            for (int k = 0; k < nRight[i]; ++k)
                matrix[below[i][j]][right[i][k]] = 1.0;
    }
}

bool Circuit::solve(double inputVolts, bool dc)
{
    const auto previous = x;
    network(dc);
    const auto linearStep = matrix;
    rhs[coilIn] += inputVolts * inputConductance * inputSensitivity;
    const auto history = rhs;
    const int limit = dc ? 60 : 18;
    for (int it = 0; it < limit; ++it)
    {
        matrix = linearStep;
        rhs = history;
        bipolars();
        fet();
        for (int i = 0; i < size; ++i)
        {
            const double inverse = 1.0 / matrix[i][i];
            for (int j = 0; j < nBelow[i]; ++j)
            {
                const int row = below[i][j];
                const double factor = matrix[row][i] * inverse;
                for (int k = 0; k < nRight[i]; ++k)
                {
                    const int col = right[i][k];
                    matrix[row][col] -= factor * matrix[i][col];
                }
                rhs[row] -= factor * rhs[i];
            }
        }
        double maxStep = 0.0;
        for (int i = size - 1; i >= 0; --i)
        {
            double value = rhs[i];
            for (int k = 0; k < nRight[i]; ++k)
            {
                const int col = right[i][k];
                value -= matrix[i][col] * rhs[col];
            }
            rhs[i] = value / matrix[i][i];
            if (!std::isfinite(rhs[i]))
            {
                x = previous;
                return false;
            }
            maxStep = std::max(maxStep, std::abs(rhs[i] - x[i]));
        }
        if (maxStep < 2e-6)
        {
            x = rhs;
            return true;
        }
        double damping = 1.0;
        // No junction can change by more than twice the maximum node step.
        if (maxStep > 0.0375)
        {
            auto limitJunction = [&](Node anode, Node cathode)
            {
                const double old = x[anode] - x[cathode];
                const double next = rhs[anode] - rhs[cathode];
                const double rise = next - old;
                const double allowed = std::max(0.075, 0.50 - old);
                if (rise > allowed) damping = std::min(damping, allowed / rise);
            };
            limitJunction(base1, emitter1); limitJunction(base1, collector12);
            limitJunction(emitter1, emitter2); limitJunction(emitter1, collector12);
            limitJunction(base3, emitter3); limitJunction(base3, collector3);
            limitJunction(base4, emitter4); limitJunction(base4, collector4);
            limitJunction(base5, emitter5); limitJunction(base5, collector5);
            limitJunction(emitter6, base6); limitJunction(control, base6);
            limitJunction(emitter7, base7); limitJunction(control, base7);
            limitJunction(base8, emitter8); limitJunction(base8, collector8);
            limitJunction(gate, drain); limitJunction(gate, source);
        }
        for (int i = 0; i < size; ++i)
            x[i] += damping * (rhs[i] - x[i]);
    }
    x = previous;
    return false;
}

void Circuit::updateHistory()
{
    for (std::size_t i = 0; i < capCount; ++i)
    {
        auto& b = capacitors[i];
        const double v = voltage(b.a) - voltage(b.b);
        b.pastI = 2.0 * b.value / dt * (v - b.pastV) - b.pastI;
        b.pastV = v;
    }
    for (std::size_t i = 0; i < indCount; ++i)
    {
        auto& b = inductors[i];
        const double v = voltage(b.a) - voltage(b.b);
        const double xl = 2.0 * b.value / dt;
        const double r = inductorResistance[i];
        b.pastI = (v + b.pastV + (xl - r) * b.pastI) / (r + xl);
        b.pastV = v;
    }
}

double Circuit::tick(double sourceVolts)
{
    if (solve(sourceVolts * (port.lowInput ? ratio : 1.0), false))
        updateHistory();
    else
        ++rejected;
    if (port.output == 2) return x[aux];
    return x[coilOut] / (port.output == 0 ? ratio : 1.0);
}

double Circuit::controlVolts() const { return x[control]; }
}
