#pragma once

#include <algorithm>
#include <cmath>

namespace dse::deck {

struct Resistor { int a, b; double g; int mask; };
struct Capacitor { int a, b; double c; };

struct BjtModel {
    double polarity, is, bf, br, nf, nr, vaf, var, ikf, ikr, ise, isc, ne, nc, nk;
    double cje, vje, mje, cjc, vjc, mjc, fc, tf, tr, xtf, vtf, itf, xcjc;
    bool operator==(const BjtModel&) const = default;
};
struct FetModel { double is, vto, beta, lambda, cgs, cgd, pb, fc; };
struct DiodeModel { double is, n, isr, nr, ikf, cjo, vj, m, fc, tt, bv, ibv; };
struct Bjt { int c, b, e; BjtModel model; };
struct Fet { int d, g, s; FetModel model; };
struct Diode { int p, n; DiodeModel model; };

}

namespace dse::device {

// Value and exact partial derivatives relative to two terminal voltages.
// Differentiating the same equations used in the residual keeps Newton's
// Jacobian consistent across saturation and charge-storage regions.
struct Jet {
    double v, x = 0.0, y = 0.0;
    constexpr Jet(double value, double dx = 0.0, double dy = 0.0) : v(value), x(dx), y(dy) {}
};

inline Jet operator+(Jet a, Jet b) { return {a.v + b.v, a.x + b.x, a.y + b.y}; }
inline Jet operator-(Jet a, Jet b) { return {a.v - b.v, a.x - b.x, a.y - b.y}; }
inline Jet operator-(Jet a) { return {-a.v, -a.x, -a.y}; }
inline Jet operator*(Jet a, Jet b) {
    return {a.v * b.v, a.x * b.v + a.v * b.x, a.y * b.v + a.v * b.y};
}
inline Jet operator/(Jet a, Jet b) {
    const double inverse = 1.0 / b.v;
    const double value = a.v * inverse;
    return {value, (a.x - value * b.x) * inverse, (a.y - value * b.y) * inverse};
}

inline double valueOf(double a) noexcept { return a; }
inline double valueOf(Jet a) noexcept { return a.v; }

inline double power(double a, double exponent) {
    return exponent == 0.5 ? std::sqrt(a) : std::pow(a, exponent);
}

inline Jet power(Jet a, double exponent) {
    const double value = power(a.v, exponent);
    const double derivative = exponent * value / a.v;
    return {value, derivative * a.x, derivative * a.y};
}

inline constexpr double exp38 = 3.1855931757113756e16;

inline double expLimited(double a) {
    return a > 38.0 ? exp38 * (a - 37.0) : std::exp(a);
}

inline Jet expLimited(Jet a) {
    // Linear continuation prevents overflow during trial Newton steps.
    if (a.v > 38.0)
        return exp38 * (a - 37.0);
    const double value = std::exp(a.v);
    return {value, value * a.x, value * a.y};
}

inline constexpr double thermalVoltage = 0.025864925786;

// SPICE reverse-bias continuation avoids an exponential dead zone.
template<class Number>
Number junction(Number voltage, double is, double n = 1.0) {
    if (is == 0.0)
        return 0.0;
    const Number scaled = voltage / (thermalVoltage * n);
    if (valueOf(scaled) < -3.0) {
        const Number inverse = -3.0 / (2.718281828459045 * scaled);
        return -is * (1.0 + inverse * inverse * inverse);
    }
    return is * (expLimited(scaled) - 1.0);
}

template<class Number>
Number depletion(Number v, double c, double potential, double m, double fc) {
    if (c == 0.0)
        return 0.0;
    const double knee = fc * potential;
    const double exponent = 1.0 - m;
    if (valueOf(v) < knee)
        return c * potential / exponent * (1.0 - power(1.0 - v / potential, exponent));
    const double factor = std::pow(1.0 - fc, -m);
    const double charge = c * potential / exponent * (1.0 - (1.0 - fc) * factor);
    const Number delta = v - knee;
    return charge + c * factor * delta * (1.0 + (m / (2.0 * (potential - knee))) * delta);
}

template<class Number>
struct Bipolar {
    Number ce, be, bc, qe, qc;
};

template<class Number>
Bipolar<Number> bipolar(const deck::BjtModel& p, Number vbe, Number vbc) {
    const Number forward = junction(vbe, p.is, p.nf);
    const Number reverse = junction(vbc, p.is, p.nr);
    Number early = 1.0;
    if (p.vaf != 0.0)
        early = early - vbc / p.vaf;
    if (p.var != 0.0)
        early = early - vbe / p.var;
    if (valueOf(early) < 0.05)
        early = 0.05;

    Number injection = 1.0;
    if (p.ikf != 0.0)
        injection = injection + 4.0 * forward / p.ikf;
    if (p.ikr != 0.0)
        injection = injection + 4.0 * reverse / p.ikr;
    const Number highInjection = valueOf(injection) > 1.0 ? power(injection, p.nk) : Number(1.0);
    const Number inverseBaseCharge = 2.0 * early / (1.0 + highInjection);
    Number transit = p.tf;
    if (p.xtf != 0.0 && valueOf(vbe) > 0.0 && valueOf(forward) > 0.0) {
        const Number ratio = p.itf != 0.0 ? forward / (forward + p.itf) : Number(1.0);
        const Number modulation = p.vtf != 0.0 ? expLimited(vbc / (1.44 * p.vtf)) : Number(1.0);
        transit = transit * (1.0 + p.xtf * modulation * ratio * ratio);
    }
    return {(forward - reverse) * inverseBaseCharge,
            forward / p.bf + junction(vbe, p.ise, p.ne),
            reverse / p.br + junction(vbc, p.isc, p.nc),
            depletion(vbe, p.cje, p.vje, p.mje, p.fc) + transit * forward * inverseBaseCharge,
            depletion(vbc, p.xcjc * p.cjc, p.vjc, p.mjc, p.fc) + p.tr * reverse};
}

template<class Number>
struct FieldEffect {
    Number ds, gs, gd, qs, qd;
};

template<class Number>
FieldEffect<Number> fieldEffect(const deck::FetModel& p, Number vgs, Number vgd) {
    const Number vds = vgs - vgd;
    const bool forward = valueOf(vds) >= 0.0;
    const Number drain = forward ? vds : -vds;
    const Number overdrive = (forward ? vgs : vgd) - p.vto;
    Number channel = 0.0;
    if (valueOf(overdrive) > 0.0) {
        const Number linear = valueOf(drain) < valueOf(overdrive) ? drain : overdrive;
        channel = (forward ? p.beta : -p.beta) * (1.0 + p.lambda * drain) *
                  linear * (2.0 * overdrive - linear);
    }
    return {channel, junction(vgs, p.is), junction(vgd, p.is),
            depletion(vgs, p.cgs, p.pb, 0.5, p.fc),
            depletion(vgd, p.cgd, p.pb, 0.5, p.fc)};
}

template<class Number>
struct JunctionDiode { Number current, charge; };

template<class Number>
JunctionDiode<Number> diode(const deck::DiodeModel& p, Number voltage) {
    Number current = junction(voltage, p.is, p.n);
    if (p.ikf > 0.0 && valueOf(current) > 0.0) {
        const Number root = power(current / p.ikf, 0.5);
        current = current / (1.0 + root);
    }
    current = current + junction(voltage, p.isr, p.nr);
    if (p.bv > 0.0 && valueOf(voltage) < -p.bv + 1.0) {
        const Number breakdown = (-voltage - p.bv) / (p.n * thermalVoltage);
        current = current - p.ibv * expLimited(breakdown);
    }
    return {current, depletion(voltage, p.cjo, std::min(p.vj, 2.0), p.m, p.fc) + p.tt * current};
}

}
