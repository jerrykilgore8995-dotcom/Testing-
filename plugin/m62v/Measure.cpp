#include "Circuit.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <string>
#include <vector>

namespace
{
constexpr double fs = 44100.0, pi = 3.14159265358979323846;
double vt(double dbv) { return std::sqrt(2.0) * std::pow(10.0, dbv / 20.0); }
double db(double volts) { return 20.0 * std::log10(std::max(1e-25, volts)); }

struct Measurement { double level, phase, thd, control; };
Measurement sine(m62v::Circuit& c, double level, double hz, double settle)
{
    const double angle = 2 * pi * hz / fs;
    const int warm = static_cast<int>(settle * fs);
    const int coherent = int(fs) / std::gcd(int(fs), int(hz));
    const int samples = ((int(0.08 * fs) + coherent - 1) / coherent) * coherent;
    std::array<double, 20> real{}, imag{};
    const auto amplitude = vt(level);
    for (int i = -warm; i < samples; ++i)
    {
        const double a = angle * i;
        const auto y = c.tick(amplitude * std::sin(a));
        if (i < 0) continue;
        for (int k = 1; k <= 20 && k * hz < fs / 2; ++k)
        {
            real[k-1] += y * std::sin(k*a);
            imag[k-1] += y * std::cos(k*a);
        }
    }
    const double fundamental = std::hypot(real[0], imag[0]);
    double harmonics = hz * 2 >= fs / 2 ? std::numeric_limits<double>::quiet_NaN() : 0.0;
    for (std::size_t k = 1; k < real.size(); ++k)
        harmonics += real[k]*real[k] + imag[k]*imag[k];
    return {db(std::sqrt(2.0) * fundamental / samples),
            std::atan2(imag[0], real[0]) * 180 / pi,
            100.0 * std::sqrt(harmonics) / fundamental, c.controlVolts()};
}
struct Timing { double attack, recovery; };

double thresholdFor(m62v::Circuit& reference, int distance)
{
    const auto linearGain = sine(reference, -85, 1000, 0.15).level + 85.0;
    const auto plateau = sine(reference, -36 + (2-distance)*6.0, 1000, 0.25).level;
    return plateau - linearGain;
}

Timing steps(m62v::Circuit& c, double lowDbv, double highDbv)
{
    // Zero-crossing 1 kHz steps. One half-cycle fits the specified
    // attack window. Keep the zero-crossing direction fixed across tests.
    constexpr int carrier = 1000;
    constexpr int halfCycles = 8000;
    std::vector<double> peak(halfCycles, 0.0), energy(halfCycles, 0.0);
    const double lo = vt(lowDbv), hi = vt(highDbv);
    for (int i = 0; i < int(halfCycles * fs / (2*carrier)); ++i)
    {
        const double t = i / fs;
        const bool loud = t >= 1.0 && t < 2.0;
        const auto at = std::size_t(t * 2 * carrier);
        const auto y = c.tick((loud ? hi : lo) * std::sin(2*pi*carrier*t));
        peak[at] += y*y;
        energy[at] += 1.0;
    }
    const auto rms = [&](int at) { return std::sqrt(peak[at]/energy[at]); };
    const auto final = [&](int at)
    {
        double sum = 0;
        for (int i=at-80;i<at;++i) sum += rms(i);
        return sum / 80.0;
    };
    const auto attackReference = final(4000);
    const auto recoveryReference = final(7999);
    const auto settled = [&](int begin, int end, int hold, double ref)
    {
        for (int i=begin;i<end-hold;++i)
        {
            bool inside = true;
            for (int j=i;j<i+hold;++j)
                inside = inside && std::abs(db(rms(j)/ref)) <= 2.0;
            if (inside) return (i-begin+1)*0.5;
        }
        return std::numeric_limits<double>::quiet_NaN();
    };
    return {settled(2000,4000,8,attackReference), settled(4000,7999,40,recoveryReference)};
}

}

int main(int argc, char** argv)
{
    using namespace m62v;
    std::cout << std::fixed << std::setprecision(5);
    if (argc > 1 && std::string(argv[1]) == "--bench")
    {
        constexpr std::size_t blocks = 180, samplesPerBlock = 512;
        std::array<Circuit, 2> c;
        for (auto& channel : c) channel.prepare(fs, Port{});
        std::array<double,blocks> duration{};
        std::array<double,samplesPerBlock> x{};
        double checksum = 0.0;
        for (std::size_t block=0;block<blocks;++block)
        {
            const std::size_t mode = block / 60;
            for (auto& channel : c) channel.setDistance(int(mode));
            for (std::size_t i=0;i<x.size();++i)
            {
                const double t = double(block * x.size() + i) / fs;
                const double burst = 0.15 + 0.85 * double(block % 20 < 5);
                x[i] = vt(-31.0) * burst * (0.65 * std::sin(2*pi*91*t)
                     + 0.35 * std::cos(2*pi*987*t));
            }
            const auto start = std::chrono::steady_clock::now();
            for (auto& channel : c)
                for (double sample : x) checksum += channel.tick(sample);
            duration[block] = std::chrono::duration<double,std::milli>(
                std::chrono::steady_clock::now()-start).count();
        }
        std::sort(duration.begin(), duration.end());
        const auto p99 = duration[std::size_t(std::ceil(blocks * 0.99)) - 1];
        const auto failures = c[0].failures() + c[1].failures();
        std::cout << "Stereo 44.1 kHz / 512 samples, mean "
            << std::accumulate(duration.begin(), duration.end(), 0.0) / blocks
            << " ms, p99 " << p99 << " ms, worst " << duration.back()
            << " ms, failed samples " << failures << ", checksum " << checksum << '\n';
        return failures == 0 && p99 < 11.6 && std::isfinite(checksum) ? 0 : 1;
    }
    if (argc > 1 && std::string(argv[1]) == "--timing")
    {
        std::cout << "distance_in,inferred_threshold_dbv,attack_ms,recovery_ms,failed_samples\n";
        for (int d=0; d<3; ++d)
        {
            Circuit c;
            const Port p{75.0,33000.0,d,false,1};
            c.prepare(fs,p);
            const double threshold = thresholdFor(c,d);
            c.prepare(fs,p);
            const auto t = steps(c,threshold,threshold+20.0);
            std::cout << 6+d*6 << ',' << threshold << ',' << t.attack << ','
                      << t.recovery << ',' << c.failures() << '\n';
        }
        return 0;
    }
    std::cout << "distance,frequency_hz,input_dbv,output_dbv,gain_db,phase_deg,thd_percent,control_v,failed_samples\n";
    const auto print = [](int distance, double level, double hz, Circuit& c, double settle)
    {
        const auto m = sine(c, level, hz, settle);
        std::cout << distance << ',' << hz << ',' << level << ',' << m.level << ','
                  << m.level-level << ',' << m.phase << ',' << m.thd << ',' << m.control
                  << ',' << c.failures() << '\n';
    };
    for (int distance = 0; distance < 3; ++distance)
    {
        for (const auto level : {-80., -64., -56., -50., -44., -38., -32., -26., -20., -14., -8.})
        {
            Circuit c;
            c.prepare(fs, Port{75.0,33000.0,distance,false,1});
            print(6 + distance*6, level, 1000, c, 0.50);
        }
    }
    for (const auto hz : {40., 100., 1000., 5000., 10000., 15000., 20000.})
    {
        Circuit c;
        c.prepare(fs, Port{75.0,33000.0,2,false,1});
        print(18,-80,hz,c,0.25);
    }
}
