#include "Cat22.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <vector>

int main(int argc, char** argv) {
    if (argc < 6 || argc > 8) {
        std::cerr << "Usage: Cat22Render rate mode frequency input_dbu seconds [prewarp_hz [block_internal_frames]]\n";
        return 2;
    }
    const double rate = std::atof(argv[1]), frequency = std::atof(argv[3]);
    const int mode = std::atoi(argv[2]);
    const double peak = 0.775 * std::sqrt(2.0) * std::pow(10.0, std::atof(argv[4]) / 20.0);
    const int samples = static_cast<int>(rate * std::atof(argv[5]));
    const double prewarp = argc >= 7 ? std::atof(argv[6]) : 0.0;
    const int block = argc == 8 ? std::atoi(argv[7]) : 512;
    dse::Cat22 circuit;
    if (block <= 0 || samples <= 0 || !circuit.prepare(rate, static_cast<dse::Mode>(mode), prewarp)) {
        std::cerr << "Failed to initialize the DC operating point or invalid render duration.\n";
        return 3;
    }
    std::vector<double> source(samples), input(samples), pin4(samples), output(samples);
    std::vector<double> blockTime;
    const double step = 2.0 * std::numbers::pi * frequency / rate;
    for (int i = 0; i < samples; ++i)
        source[i] = peak * std::sin(step * i);
    using Clock = std::chrono::steady_clock;
    for (int offset = 0; offset < samples; offset += block) {
        const auto start = Clock::now();
        const int end = std::min(samples, offset + block);
        for (int i = offset; i < end; ++i) {
            output[i] = circuit.tick(source[i]);
            input[i] = circuit.moduleInput();
            pin4[i] = circuit.moduleOutput();
        }
        if (end - offset == block)
            blockTime.push_back(std::chrono::duration<double, std::milli>(Clock::now() - start).count());
    }
    std::sort(blockTime.begin(), blockTime.end());
    std::cerr << "failures=" << circuit.failures() << " mean_iterations="
              << static_cast<double>(circuit.iterations()) / samples;
    if (!blockTime.empty())
        std::cerr << " block_p50_ms=" << blockTime[blockTime.size() / 2]
                  << " block_p99_ms=" << blockTime[static_cast<std::size_t>(std::ceil(0.99 * blockTime.size())) - 1]
                  << " block_max_ms=" << blockTime.back();
    std::cerr << " factorizations=" << circuit.factorizations() << '\n';
    std::cout << std::setprecision(12) << "seconds,source_v,input_v,pin4_v,line_v\n";
    for (int i = 0; i < samples; ++i)
        std::cout << static_cast<double>(i) / rate << ',' << source[i] << ','
                  << input[i] << ',' << pin4[i] << ',' << output[i] << '\n';
    return circuit.failures() ? 4 : 0;
}
