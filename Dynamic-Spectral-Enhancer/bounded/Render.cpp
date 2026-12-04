#include "Engine.h"

#include <algorithm>
#include <array>
#include <charconv>
#include <chrono>
#include <iostream>
#include <string_view>
#include <vector>

int main(int argc, char** argv) {
    int mode = -1;
    const bool trace = argc == 3 && std::string_view(argv[2]) == "--branches";
    if (argc != 2 && !trace) {
        std::cerr << "Usage: Cat22BoundedRender mode [--branches] < mono_voltage_samples\n";
        return 2;
    }
    const std::string_view text(argv[1]);
    const auto parsed = std::from_chars(text.data(), text.data() + text.size(), mode);
    if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size() || mode < 0 || mode >= 3)
        return 2;

    std::vector<double> input;
    double voltage = 0;
    while (std::cin >> voltage)
        input.push_back(voltage);
    if (!std::cin.eof() || input.empty())
        return 2;
    std::vector<double> output(input.size());
    std::vector<std::array<double, 4>> contributions(trace ? input.size() : 0);
    std::array<dse::bounded::Engine, 2> engines;
    for (auto& engine : engines)
        engine.reset(mode);

    constexpr std::size_t block = 512;
    std::vector<double> timing;
    double sum = 0;
    for (std::size_t offset = 0; offset < input.size(); offset += block) {
        const auto start = std::chrono::steady_clock::now();
        for (std::size_t i = offset; i < std::min(offset + block, input.size()); ++i) {
            output[i] = engines[0].tick(input[i], true, trace ? &contributions[i] : nullptr);
            sum += std::abs(engines[1].tick(-input[i]));
        }
        const auto elapsed = std::chrono::steady_clock::now() - start;
        if (offset + block <= input.size())
            timing.push_back(std::chrono::duration<double, std::milli>(elapsed).count());
    }
    std::sort(timing.begin(), timing.end());
    if (!timing.empty()) {
        std::cerr << "stereo_p50_ms=" << timing[timing.size() / 2]
                  << " stereo_max_ms=" << timing.back()
                  << " latency_samples=" << dse::bounded::Engine::latency
                  << " second_channel_abs_sum=" << sum << '\n';
    }
    std::cout.precision(16);
    for (std::size_t i = 0; i < output.size(); ++i) {
        std::cout << output[i];
        if (trace)
            for (const double band : contributions[i])
                std::cout << ',' << band;
        std::cout << '\n';
    }
}
