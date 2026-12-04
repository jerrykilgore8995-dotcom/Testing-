#include "Cat22.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <numbers>
#include <vector>

namespace {

constexpr int hostFrames = 512;
constexpr double hostRate = 44100.0;

double stimulus(int frame, int steps, int channel) {
    const int block = frame / steps;
    const double t = static_cast<double>(frame) / (hostRate * steps / hostFrames);
    if (block < 2 || block >= 12)
        return 0.0;
    const double cycle = 2 * std::numbers::pi * t;
    const double phase = channel == 0 ? 0.0 : 0.8;
    const double mixed = 0.07 * std::sin(100.0 * cycle + phase)
                        + 0.025 * std::sin(900.0 * cycle)
                        + 0.012 * std::sin(12600.0 * cycle + phase);
    if (block < 8)
        return mixed;
    if (block < 10)
        return 4.0 * mixed;
    return 0.45 * std::sin(1000.0 * cycle + phase);
}

}

int main(int argc, char** argv) {
    if (argc > 4) {
        std::cerr << "Usage: Cat22StereoStress [substeps [prewarp_hz [max_block_ms]]]\n";
        return 2;
    }
    const int substeps = argc > 1 ? std::atoi(argv[1]) : 1;
    const double prewarp = argc > 2 ? std::atof(argv[2]) : 0.0;
    if (substeps != 1 && substeps != 2 && substeps != 4)
        return 2;
    char* end = nullptr;
    const double ceiling = argc == 4 ? std::strtod(argv[3], &end) : 0.0;
    if (argc == 4 && (end == argv[3] || *end != '\0' || !std::isfinite(ceiling) || ceiling <= 0))
        return 2;
    const int steps = substeps * hostFrames;
    constexpr int blocks = 16;
    std::vector<std::array<double, 2>> source(steps * blocks);
    for (std::size_t i = 0; i < source.size(); ++i)
        for (int channel = 0; channel < 2; ++channel)
            source[i][channel] = stimulus(static_cast<int>(i), steps, channel);

    bool failed = false;
    bool exceeded = false;
    std::cout << "mode,internal_rate_hz,prewarp_hz,channels,host_frames,blocks,"
                 "nonfinite_samples,rejected_samples,peak_v,p50_ms,p99_ms,max_ms,"
                 "residual_evaluations,factorizations,subdivided_samples\n";
    for (int mode = 0; mode < 3; ++mode) {
        std::array<dse::Cat22, 2> pair;
        for (auto& circuit : pair)
            if (!circuit.prepare(hostRate * substeps, static_cast<dse::Mode>(mode), prewarp))
                return 3;
        unsigned nonfinite = 0;
        double peak = 0.0;
        std::array<double, blocks> elapsed{};
        for (int block = 0; block < blocks; ++block) {
            const auto start = std::chrono::steady_clock::now();
            for (int frame = block * steps; frame < (block + 1) * steps; ++frame) {
                for (int channel = 0; channel < 2; ++channel) {
                    const double output = pair[channel].tick(source[frame][channel]);
                    nonfinite += !std::isfinite(output);
                    peak = std::max(peak, std::abs(output));
                }
            }
            elapsed[block] = std::chrono::duration<double, std::milli>(
                std::chrono::steady_clock::now() - start).count();
        }
        std::sort(elapsed.begin(), elapsed.end());
        const unsigned rejected = pair[0].failures() + pair[1].failures();
        failed |= (rejected != 0 || nonfinite != 0);
        exceeded |= ceiling > 0.0 && elapsed.back() > ceiling;
        std::cout << mode << ',' << hostRate * substeps << ',' << prewarp << ",2,"
                  << hostFrames << ',' << blocks << ',' << nonfinite << ',' << rejected << ','
                  << peak << ',' << elapsed[blocks / 2] << ',' << elapsed.back() << ','
                  << elapsed.back() << ','
                  << pair[0].iterations() + pair[1].iterations() << ','
                  << pair[0].factorizations() + pair[1].factorizations() << ','
                  << pair[0].subdivisions() + pair[1].subdivisions() << '\n' << std::flush;
    }
    if (failed)
        return 4;
    if (exceeded) {
        std::cerr << "At least one stereo block exceeded " << ceiling << " ms.\n";
        return 5;
    }
    return 0;
}
