#pragma once

#include "Devices.h"

#include <array>
#include <type_traits>
#include <vector>

namespace dse::device {

// Each table contains values and analytic slopes of the device model,
// converted to cubic Hermite coefficients at initialization. Each
// interpolated value and slope comes from the same polynomial piece.
struct BipolarLookup {
    using Values = std::array<double, 4>;
    struct Piece { Values a, b, c, d; };
    struct Junction { std::vector<Piece> reverse, forward; };
    static constexpr double low = -24.;
    static constexpr double knee = -.25;
    static constexpr double high = 1.;
    static constexpr double reverseStep = 1. / 32.;
    static constexpr double forwardStep = 1. / 1024.;

    deck::BjtModel model;
    Junction emitter, collector;

    template<class Number>
    std::array<Number, 4> exact(Number voltage, bool isEmitter) const {
        const auto own = junction(voltage, model.is, isEmitter ? model.nf : model.nr);
        const auto leakage = junction(voltage, isEmitter ? model.ise : model.isc,
                                      isEmitter ? model.ne : model.nc);
        const auto base = own / (isEmitter ? model.bf : model.br) + leakage;
        const auto charge = isEmitter
            ? depletion(voltage, model.cje, model.vje, model.mje, model.fc)
            : depletion(voltage, model.xcjc * model.cjc, model.vjc, model.mjc, model.fc);
        const auto modulation = !isEmitter && model.xtf > 0 && model.vtf > 0
            ? expLimited(voltage / (1.44 * model.vtf))
            : Number(1.);
        return {own, base, charge, modulation};
    }

    std::vector<Piece> build(double from, double to, double step, bool isEmitter) const {
        const int count = static_cast<int>((to - from) / step);
        std::vector<Piece> result(count);
        auto first = exact(Jet(from, 1, 0), isEmitter);
        for (int i = 0; i < count; ++i) {
            const auto next = exact(Jet(from + step * (i + 1), 1, 0), isEmitter);
            auto& piece = result[i];
            for (int j = 0; j < 4; ++j) {
                const double a = first[j].v, b = step * first[j].x;
                const double diff = next[j].v - a, nextSlope = step * next[j].x;
                piece.a[j] = a;
                piece.b[j] = b;
                piece.c[j] = 3 * diff - 2 * b - nextSlope;
                piece.d[j] = -2 * diff + b + nextSlope;
            }
            first = next;
        }
        return result;
    }

    explicit BipolarLookup(const deck::BjtModel& p) : model(p) {
        emitter.reverse = build(low, knee, reverseStep, true);
        emitter.forward = build(knee, high, forwardStep, true);
        collector.reverse = build(low, knee, reverseStep, false);
        collector.forward = build(knee, high, forwardStep, false);
    }

    template<class Number>
    std::array<Number, 4> evaluate(Number v, bool isEmitter) const {
        const double voltage = valueOf(v);
        if (!(voltage >= low && voltage < high))
            return exact(v, isEmitter);
        const auto& table = isEmitter ? emitter : collector;
        const bool reverse = voltage < knee;
        const double scale = reverse ? 1 / reverseStep : 1 / forwardStep;
        const double position = (voltage - (reverse ? low : knee)) * scale;
        const auto& set = reverse ? table.reverse : table.forward;
        const int index = std::min(static_cast<int>(position), static_cast<int>(set.size()) - 1);
        const auto& p = set[index];
        const double t = position - index;
        std::array<Number, 4> result{Number(0), Number(0), Number(0), Number(0)};
        for (int j = 0; j < 4; ++j) {
            const double y = p.a[j] + t * (p.b[j] + t * (p.c[j] + t * p.d[j]));
            if constexpr (std::is_same_v<Number, Jet>) {
                const double slope = scale * (p.b[j] + t * (2 * p.c[j] + 3 * t * p.d[j]));
                result[j] = Jet(y, slope * v.x, slope * v.y);
            } else {
                result[j] = y;
            }
        }
        return result;
    }

    template<class Number>
    Bipolar<Number> evaluate(Number vbe, Number vbc) const {
        const auto e = evaluate(vbe, true);
        const auto c = evaluate(vbc, false);
        const auto& p = model;
        Number early = 1.0;
        if (p.vaf != 0.0)
            early = early - vbc / p.vaf;
        if (p.var != 0.0)
            early = early - vbe / p.var;
        if (valueOf(early) < .05)
            early = .05;
        Number injection = 1.0;
        if (p.ikf != 0.0)
            injection = injection + 4.0 * e[0] / p.ikf;
        if (p.ikr != 0.0)
            injection = injection + 4.0 * c[0] / p.ikr;
        Number boost = 1.0;
        if (valueOf(injection) > 1.0) {
            if (valueOf(injection) < 1.025) {
                const double t = p.nk;
                const auto d = injection - 1.0;
                // Binomial series for the near-unity high-injection term.
                const auto fourth = 1.0 / 24.0 + d * (t - 4.0) / 120.0;
                const auto third = 1.0 / 6.0 + d * (t - 3.0) * fourth;
                boost = 1.0 + d * t * (1.0 + d * (t - 1.0) * (.5 + d * (t - 2.0) * third));
            } else {
                boost = power(injection, p.nk);
            }
        }
        const auto inverse = 2.0 * early / (1.0 + boost);
        Number transit = p.tf;
        if (p.xtf != 0.0 && valueOf(vbe) > 0.0 && valueOf(e[0]) > 0.0) {
            const auto ratio = p.itf != 0.0 ? e[0] / (e[0] + p.itf) : Number(1.0);
            transit = transit * (1.0 + p.xtf * c[3] * ratio * ratio);
        }
        return {(e[0] - c[0]) * inverse, e[1], c[1],
                e[2] + transit * e[0] * inverse, c[2] + p.tr * c[0]};
    }
};

}
