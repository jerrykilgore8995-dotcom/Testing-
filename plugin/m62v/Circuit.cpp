#include "Circuit.h"
#include "DeviceModels.h"
#include <algorithm>
#include <cmath>
#include <utility>

namespace m62v
{
namespace
{
constexpr double supply = 9.0;
using namespace semiconductor;
constexpr double ratio = 10.0;
constexpr double pot = 50000.0;
constexpr double highWindingOhms = 850.0;
constexpr double referredLowWindingOhms = 300.0;
constexpr double coreLossOhms = 93000.0;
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
    linearDirty = true;
    const double fraction = potFraction(dial);
    potTop = 1.0 / std::max(1.0, pot * (1.0 - fraction));
    potBottom = 1.0 / std::max(1.0, pot * fraction);
}

void Circuit::setDistance(int position)
{
    const int next = std::clamp(position, 0, 2);
    if (port.distance == next) return;
    port.distance = next;
    linearDirty = true;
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
    if (patternReady)
    {
        if (a != ground) coefficients[offsets[a][w]] += derivative;
        if (b != ground) coefficients[offsets[b][w]] -= derivative;
    }
    else
    {
        if (a != ground) matrix[a][w] += derivative;
        if (b != ground) matrix[b][w] -= derivative;
    }
}

void Circuit::prepare(double sampleRate, Port configuration)
{
    port = configuration;
    patternReady = false;
    linearDirty = true;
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
    resistor(control, ground, 1e6);
    cap(control, ground, 2e-6);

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

    // Internal series resistances come from the device cards.
    for (const auto& q : devices)
    {
        const auto& m = q.pnp ? diodesMmbt4403 : onsemi2n5088;
        resistor(q.c, q.cj, m.rc);
        resistor(q.b, q.bj, m.rb);
        if (q.e != q.ej) resistor(q.e, q.ej, m.re);
    }
    deviceCharge = {};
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
    bipolars(true);
    fet(true);
    for (auto& charge : deviceCharge) charge.history = charge.trial;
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
    rhs = bias;
    if (dc || linearDirty || !patternReady)
    {
        matrix = dc ? linear : companion;
        conductance(matrix, input, wiper, potTop);
        conductance(matrix, wiper, ground, potBottom);
        conductance(matrix, attenuator, distanceNode, port.distance == 2 ? 1.0 : 1.0 / 12000.0);
        if (port.distance == 0) conductance(matrix, distanceNode, ground, 1.0 / 5600.0);
        if (dc)
            for (std::size_t i = 0; i < indCount; ++i)
                conductance(matrix, inductors[i].a, inductors[i].b,
                            1.0 / std::max(inductorResistance[i], 0.01));
        for (std::size_t i = 0; i < entries.size(); ++i)
            linearCoefficients[i] = matrix[entries[i][0]][entries[i][1]];
        linearDirty = dc || !patternReady;
    }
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
        if (!dc)
        {
            const double xL = 2.0 * ind.value / dt;
            current(ind.a, ind.b, (ind.pastV + (xL - r) * ind.pastI) / (r + xL));
        }
    }
}

void Circuit::stampDevice(Node a, Node b, Node base, Node emitter, Node collector,
                          double polarity, double intercept, double gbe, double gbc)
{
    current(a, b, polarity * intercept);
    jacobian(a, b, base, gbe + gbc);
    jacobian(a, b, emitter, -gbe);
    jacobian(a, b, collector, -gbc);
}

Circuit::Flow Circuit::chargeFlow(ChargeState& state, Node base, Node e, Node c,
                                  double polarity, double charge, double dbe, double dbc)
{
    const double scale = 2.0 / dt;
    const double vbe = polarity * (x[base] - x[e]);
    const double vbc = polarity * (x[base] - x[c]);
    const double intercept = scale * (charge - state.history - dbe*vbe - dbc*vbc);
    state.trial = charge;
    state.base = base;
    state.emitter = e;
    state.collector = c;
    state.dbe = polarity * dbe;
    state.dbc = polarity * dbc;
    return {intercept,scale*dbe,scale*dbc};
}

void Circuit::bipolars(bool transient)
{
    for (std::size_t i = 0; i < devices.size(); ++i)
    {
        const auto& q = devices[i];
        const auto& m = q.pnp ? diodesMmbt4403 : onsemi2n5088;
        const double polarity = q.pnp ? -1.0 : 1.0;
        const double vbe = polarity * (x[q.bj] - x[q.ej]);
        const double vbc = polarity * (x[q.bj] - x[q.cj]);
        const double ef = junctionExp(vbe / thermal);
        const double er = junctionExp(vbc / thermal);
        const double recombination = m.ise * junctionExp(vbe / (thermal * m.ne));
        const double iF = m.is * (ef - 1.0), iR = m.is * (er - 1.0);
        const double gF = m.is * ef / thermal, gR = m.is * er / thermal;
        const double early = std::max(0.1, 1.0 - vbc*m.invVaf - vbe*m.invVar);
        const double root = std::sqrt(std::max(1e-12, 1.0 + 4.0 * (iF*m.invIkf + iR*m.invIkr)));
        const double injection = 2.0 / (1.0 + root);
        const double inverseCharge = early * injection;
        const double dInvBe = -m.invVar*injection - early*injection*injection*gF*m.invIkf/root;
        const double dInvBc = -m.invVaf*injection - early*injection*injection*gR*m.invIkr/root;
        auto branch = [&](double current, double gbe, double gbc)
        {
            return Flow{current - gbe*vbe - gbc*vbc,gbe,gbc};
        };
        const auto ce = branch((iF-iR)*inverseCharge,
            gF*inverseCharge+(iF-iR)*dInvBe,-gR*inverseCharge+(iF-iR)*dInvBc);
        auto be = branch(iF/m.bf+recombination-m.ise+1e-12*vbe,
                         gF/m.bf+recombination/(thermal*m.ne)+1e-12,0.0);
        auto bc = branch(iR/m.br+1e-12*vbc,0.0,gR/m.br+1e-12);
        if (transient)
        {
            const auto beJunction = m.be.evaluate(vbe);
            const auto bcJunction = m.bc.evaluate(vbc);
            const double fraction = m.xtf != 0.0 && vbe > 0.0 ? iF/(iF+m.itf) : 0.0;
            const double biasFactor = fraction != 0.0 ? m.xtf*junctionExp(vbc*m.invVtf)*fraction*fraction : 0.0;
            const double stored = m.tf*iF*(1.0+biasFactor);
            const double scale = vbe > 0.0 ? inverseCharge : 1.0;
            const double qbe = beJunction.charge + stored*scale;
            const double dBe = beJunction.cap + m.tf*gF*(1.0+biasFactor*(3.0-2.0*fraction))*scale
                + (vbe > 0.0 ? stored*dInvBe : 0.0);
            const double dBc = vbe > 0.0 ? stored*dInvBc + m.tf*iF*biasFactor*m.invVtf*scale : 0.0;
            const auto forward = chargeFlow(deviceCharge[2*i],q.bj,q.ej,q.cj,polarity,qbe,dBe,dBc);
            const auto reverse = chargeFlow(deviceCharge[2*i+1],q.bj,q.ej,q.cj,polarity,
                                    bcJunction.charge+m.tr*iR,0.0,bcJunction.cap+m.tr*gR);
            be = {be.intercept+forward.intercept,be.gbe+forward.gbe,be.gbc+forward.gbc};
            bc = {bc.intercept+reverse.intercept,bc.gbe+reverse.gbe,bc.gbc+reverse.gbc};
        }
        if (patternReady)
        {
            const std::array<Flow,3> flows{{
                {be.intercept+bc.intercept,be.gbe+bc.gbe,be.gbc+bc.gbc},
                {ce.intercept-bc.intercept,ce.gbe-bc.gbe,ce.gbc-bc.gbc},
                {-be.intercept-ce.intercept,-be.gbe-ce.gbe,-be.gbc-ce.gbc}
            }};
            const std::array<Node,3> nodes{q.bj,q.cj,q.ej};
            for (std::size_t row = 0; row < 3; ++row)
            {
                const auto& f = flows[row];
                const auto& index = bipolarOffsets[i][row];
                rhs[nodes[row]] -= polarity * f.intercept;
                coefficients[index[0]] += f.gbe+f.gbc;
                coefficients[index[1]] -= f.gbc;
                coefficients[index[2]] -= f.gbe;
            }
        }
        else
        {
            stampDevice(q.cj,q.ej,q.bj,q.ej,q.cj,polarity,ce.intercept,ce.gbe,ce.gbc);
            stampDevice(q.bj,q.ej,q.bj,q.ej,q.cj,polarity,be.intercept,be.gbe,be.gbc);
            stampDevice(q.bj,q.cj,q.bj,q.ej,q.cj,polarity,bc.intercept,bc.gbe,bc.gbc);
        }
    }
}

void Circuit::fet(bool transient)
{
    const auto& m = interfet2n5485h;
    const bool forwards = x[drain] >= x[source];
    const Node d = forwards ? drain : source;
    const Node s = forwards ? source : drain;
    const double vds = x[d] - x[s], vgs = x[gate] - x[s];
    const double over = std::max(0.0, vgs - m.vto);
    const double v = std::min(over, vds);
    const double channel = m.beta * v * (2.0 * over - v);
    const double vmod = 1.0 + m.lambda * vds;
    const double id = channel * vmod;
    const double gd = 2.0 * m.beta * (over - v) * vmod + channel * m.lambda;
    const double gg = 2.0 * m.beta * v * vmod;
    jacobian(d, s, d, gd);
    jacobian(d, s, s, -gd);
    jacobian(d, s, gate, gg);
    jacobian(d, s, s, -gg);
    current(d, s, id - gd * vds - gg * vgs);
    std::size_t chargeIndex = 2 * devices.size();
    for (const auto lead : {drain, source})
    {
        const double vj = x[gate] - x[lead];
        const double exp = junctionExp(vj / thermal);
        const double g = m.is * exp / thermal;
        jacobian(gate, lead, gate, g + 1e-12);
        jacobian(gate, lead, lead, -g - 1e-12);
        current(gate, lead, m.is * (exp - 1.0) - g * vj);
        if (transient)
        {
            const auto q = m.gate.evaluate(vj);
            const auto flow = chargeFlow(deviceCharge[chargeIndex++],gate,lead,lead,1.0,
                                         q.charge,q.cap,0.0);
            stampDevice(gate,lead,gate,lead,lead,1.0,flow.intercept,flow.gbe,flow.gbc);
        }
    }
}

void Circuit::analyzePattern()
{
    network(false);
    bipolars(true);
    fet(true);
    auto mark = [this](Node a, Node b)
    {
        matrix[a][b] = matrix[b][a] = 1.0;
    };
    // Reserve all junction entries even when a device is cut off at idle.
    for (const auto& q : devices)
    {
        mark(q.cj,q.bj);
        mark(q.cj,q.ej);
        mark(q.bj,q.ej);
    }
    mark(drain, gate);
    mark(source, gate);
    mark(drain, source);
    nBelow = {};
    nRight = {};
    // Choose a sparse elimination order once at preparation. The
    // order avoids unnecessary fill while leaving all device stamps intact.
    std::array<bool,size> removed{};
    for (int step = 0; step < size; ++step)
    {
        int pivot = -1;
        int smallest = size;
        for (int node = 0; node < size; ++node)
        {
            if (removed[node]) continue;
            int degree = 0;
            for (int j = 0; j < size; ++j)
                if (!removed[j] && j != node && (matrix[node][j] != 0.0 || matrix[j][node] != 0.0))
                    ++degree;
            if (degree < smallest) { smallest = degree; pivot = node; }
        }
        order[step] = pivot;
        removed[pivot] = true;
        for (int j = 0; j < size; ++j)
        {
            if (removed[j]) continue;
            if (matrix[j][pivot] != 0.0) below[pivot][nBelow[pivot]++] = j;
            if (matrix[pivot][j] != 0.0) right[pivot][nRight[pivot]++] = j;
        }
        for (int j = 0; j < nBelow[pivot]; ++j)
            for (int k = 0; k < nRight[pivot]; ++k)
                matrix[below[pivot][j]][right[pivot][k]] = 1.0;
    }
    entries.clear();
    for (int row = 0; row < size; ++row)
    {
        offsets[row].fill(-1);
        for (int col = 0; col < size; ++col)
        {
            if (row != col && matrix[row][col] == 0.0) continue;
            offsets[row][col] = static_cast<int>(entries.size());
            entries.push_back({row,col});
        }
    }
    for (int pivot = 0; pivot < size; ++pivot)
    {
        diagonal[pivot] = offsets[pivot][pivot];
        auto& rows = elimination[pivot];
        rows.clear();
        for (int j = 0; j < nBelow[pivot]; ++j)
        {
            const int row = below[pivot][j];
            LowerRow lower{row,offsets[row][pivot],{}};
            for (int k = 0; k < nRight[pivot]; ++k)
            {
                const int col = right[pivot][k];
                lower.updates.push_back({offsets[row][col],offsets[pivot][col]});
            }
            rows.push_back(std::move(lower));
        }
        for (int k = 0; k < nRight[pivot]; ++k)
            rightOffsets[pivot][k] = offsets[pivot][right[pivot][k]];
    }
    for (std::size_t i = 0; i < devices.size(); ++i)
    {
        const auto& q = devices[i];
        const std::array<Node,3> nodes{q.bj,q.cj,q.ej};
        for (std::size_t row = 0; row < 3; ++row)
            for (std::size_t col = 0; col < 3; ++col)
                bipolarOffsets[i][row][col] = offsets[nodes[row]][nodes[col]];
    }
    patternReady = true;
    linearDirty = true;
}

bool Circuit::solve(double inputVolts, bool dc)
{
    const auto previous = x;
    network(dc);
    rhs[coilIn] += inputVolts * inputConductance;
    const auto history = rhs;
    const int limit = dc ? 60 : 18;
    Vector invPivot{};
    for (int it = 0; it < limit; ++it)
    {
        std::copy_n(linearCoefficients.begin(), entries.size(), coefficients.begin());
        rhs = history;
        bipolars(!dc);
        fet(!dc);
        for (const int i : order)
        {
            const double inverse = 1.0 / coefficients[diagonal[i]];
            invPivot[i] = inverse;
            for (const auto& row : elimination[i])
            {
                const double factor = coefficients[row.entry] * inverse;
                for (const auto& update : row.updates)
                    coefficients[update.target] -= factor * coefficients[update.pivotEntry];
                rhs[row.row] -= factor * rhs[i];
            }
        }
        double maxStep = 0.0;
        for (auto reverse = order.rbegin(); reverse != order.rend(); ++reverse)
        {
            const int i = *reverse;
            double value = rhs[i];
            for (int k = 0; k < nRight[i]; ++k)
            {
                const int col = right[i][k];
                value -= coefficients[rightOffsets[i][k]] * rhs[col];
            }
            rhs[i] = value * invPivot[i];
            if (!std::isfinite(rhs[i]))
            {
                x = previous;
                return false;
            }
            maxStep = std::max(maxStep, std::abs(rhs[i] - x[i]));
        }
        if (maxStep < 2e-6)
        {
            if (!dc)
                for (auto& charge : deviceCharge)
                {
                    const double base = rhs[charge.base] - x[charge.base];
                    const double e = rhs[charge.emitter] - x[charge.emitter];
                    const double c = rhs[charge.collector] - x[charge.collector];
                    charge.trial += charge.dbe*(base-e) + charge.dbc*(base-c);
                }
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
            for (const auto& q : devices)
            {
                limitJunction(q.pnp ? q.ej : q.bj, q.pnp ? q.bj : q.ej);
                limitJunction(q.pnp ? q.cj : q.bj, q.pnp ? q.bj : q.cj);
            }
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
    for (auto& charge : deviceCharge)
        charge.history = 2.0 * charge.trial - charge.history;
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
