#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

namespace m62v
{
namespace semiconductor
{
constexpr double thermal = 8.617333262e-5 * 300.15;
struct Junction
{
    Junction(double zeroBias, double potential, double grading)
        : c(zeroBias), p(potential), m(grading), limit(0.5 * potential),
          limitCharge(c * p * (1.0 - std::pow(0.5, 1.0 - m)) / (1.0 - m)),
          limitCap(c * std::pow(0.5, -m)), capSlope(2.0 * m * limitCap / p),
          step((limit - minimum) / segmentCount), invStep(1.0 / step)
    {
        auto low = depletion(minimum);
        for (std::size_t i = 0; i < segmentCount; ++i)
        {
            const auto high = depletion(minimum + step * (i + 1));
            const double delta = high.charge - low.charge;
            const double loSlope = low.cap * step;
            const double hiSlope = high.cap * step;
            segments[i] = {low.charge,loSlope,3.0*delta-2.0*loSlope-hiSlope,
                           loSlope+hiSlope-2.0*delta};
            low = high;
        }
    }

    struct Value { double charge, cap; };
    Value evaluate(double voltage) const
    {
        if (voltage >= limit)
        {
            const double delta = voltage - limit;
            return {limitCharge + delta * (limitCap + 0.5 * capSlope * delta),
                    limitCap + capSlope * delta};
        }
        if (voltage < minimum) return depletion(voltage);
        const double point = (voltage - minimum) * invStep;
        const auto index = std::min(static_cast<std::size_t>(point), segmentCount - 1);
        const double t = point - index;
        const auto& a = segments[index];
        return {a[0] + t*(a[1] + t*(a[2] + t*a[3])),
                invStep*(a[1] + t*(2.0*a[2] + 3.0*t*a[3]))};
    }

private:
    // Hermite interpolation preserves dQ/dV as the Newton derivative.
    Value depletion(double voltage) const
    {
        const double u = 1.0 - voltage / p;
        const double factor = m == 0.5 ? 1.0 / std::sqrt(u) : std::pow(u, -m);
        return {c * p * (1.0 - u * factor) / (1.0 - m), c * factor};
    }
    static constexpr double minimum = -12.0;
    static constexpr std::size_t segmentCount = 1024;
    std::array<std::array<double,4>,segmentCount> segments{};
    double c, p, m, limit, limitCharge, limitCap, capSlope, step, invStep;
};

struct GummelPoon
{
    double is, bf, br, invVaf, invVar, invIkf, invIkr;
    double ise, ne, rb, rc, re, tf, tr, xtf, invVtf, itf;
    Junction be, bc;
};

// Onsemi 2N5088 data sheet model at 27 C with default parameters elided.
inline const GummelPoon onsemi2n5088{
    5.911e-15,1122,1.271,1/62.37,0,1/.01492,0,
    5.911e-15,1.394,10,1.61,0,821.7e-12,4.673e-9,7,1/(1.44*4),.35,
    {4.973e-12,.75,.4146},{4.017e-12,.75,.3174}
};

// Diodes Incorporated DI_MMBT4403, also at its nominal model temperature.
inline const GummelPoon diodesMmbt4403{
    26.9e-15,274,4,1/114.0,1/20.0,1/.304,1/.750,
    23.2e-12,2,1.05,.105,.263,500e-12,82.4e-9,0,0,0,
    {36.2e-12,1.10,.500},{24.6e-12,.300,.300}
};

struct Jfet
{
    double vto, beta, lambda, is;
    Junction gate;
};

// InterFET CTC-023, 2N5485-H normalized SPICE card at 27 C.
inline const Jfet interfet2n5485h{-3.77,536e-6,.0305,14.9e-15,{2.30e-12,12.5,.5}};
}
}
