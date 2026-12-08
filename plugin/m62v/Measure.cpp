#include "Circuit.h"
#include <array>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>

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
    const int periods = std::max(3, static_cast<int>(0.08 * hz));
    const int samples = static_cast<int>(std::round(periods * fs / hz));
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
    double harmonics = 0.0;
    for (std::size_t k = 1; k < real.size(); ++k)
        harmonics += real[k]*real[k] + imag[k]*imag[k];
    return {db(std::sqrt(2.0) * fundamental / samples),
            std::atan2(imag[0], real[0]) * 180 / pi,
            100.0 * std::sqrt(harmonics) / fundamental, c.controlVolts()};
}
}

int main(int argc, char** argv)
{
    using namespace m62v;
    std::cout << std::fixed << std::setprecision(5);
    if (argc > 1 && std::string(argv[1]) == "--bench")
    {
        std::array<Circuit, 2> c;
        for (auto& channel : c) channel.prepare(fs, Port{});
        std::array<double,512> x{};
        for (std::size_t i=0;i<x.size();++i)
            x[i] = vt(-23.0) * (0.65 * std::sin(2*pi* 91*i/fs)
                + 0.35 * std::cos(2*pi*987*i/fs));
        volatile double checksum = 0.0;
        double worst = 0.0, total = 0.0;
        for (int block=0;block<100;++block)
        {
            const auto start = std::chrono::steady_clock::now();
            double sum = 0;
            for (auto& channel : c)
                for (double sample : x) sum += channel.tick(sample);
            checksum = sum;
            const auto ms = std::chrono::duration<double,std::milli>(
                std::chrono::steady_clock::now()-start).count();
            worst = std::max(worst,ms);
            total += ms;
        }
        const auto failures = c[0].failures() + c[1].failures();
        std::cout << "Stereo 44.1 kHz / 512 samples, mean " << total / 100
            << " ms, worst " << worst << " ms, failed samples " << failures
            << ", checksum " << checksum << '\n';
        return failures == 0 && total/100 < 11.6 ? 0 : 1;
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
