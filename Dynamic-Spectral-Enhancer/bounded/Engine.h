#pragma once

#include CAT22_BOUNDED_PROFILE

#include <algorithm>
#include <array>
#include <cmath>

#if defined(__AVX2__)
#include <immintrin.h>
#endif

namespace dse::bounded {

class Engine {
public:
    static constexpr int sampleRate = fit::sampleRate;
    static constexpr int latency = fit::delay;

    void reset(int mode) noexcept {
        selectedMode = mode;
        positions = 0;
        history.fill(0);
#if defined(CAT22_BAND4_SPECTRAL_FIT)
        band4Low = band4High = 0;
#endif
        for (int band = 0; band < 4; ++band) {
            auto& envelope = envelopes[band];
            const auto* dynamics = fit::dynamics[mode][band];
            envelope = {0, 0, std::exp(-1.0 / (sampleRate * dynamics[0])),
                               std::exp(-1.0 / (sampleRate * dynamics[1]))};
        }
    }

    double tick(double input, bool render = true,
                std::array<double, 4>* contributions = nullptr) noexcept {
        positions = positions == 0 ? fit::taps - 1 : positions - 1;
        history[positions] = history[positions + fit::taps] = input;
        const auto& kernels = fit::kernels[selectedMode];
        const auto* audio = history.data() + positions;
        double output = render ? dot(kernels[0], audio) : 0.0;
#if defined(CAT22_BAND4_SPECTRAL_FIT)
        double lowProbe = 0;
#endif
        for (int band = 0; band < 4; ++band) {
            const double probe = dot(kernels[5 + band], audio);
#if defined(CAT22_BAND4_SPECTRAL_FIT)
            if (band < 2)
                lowProbe += probe;
            if (band == 3 && selectedMode != 2) {
                band4Low += fit::band4Smoothing * (std::abs(lowProbe) - band4Low);
                band4High += fit::band4Smoothing * (std::abs(probe) - band4High);
            }
#endif
            const double drive = std::abs(probe) + .25 * std::max(probe, 0.0);
            auto& envelope = envelopes[band];
            envelope.fast += (1 - envelope.attack) * (drive - envelope.fast);
            envelope.slow += (1 - envelope.release) * (drive - envelope.slow);
            if (!render)
                continue;
            const double peak = std::max({envelope.fast, envelope.slow, 1e-8});
            const double inputDb = 20 * std::log10(peak);
            const double position = std::clamp((inputDb - fit::minimumDb) / fit::intervalDb,
                                               0.0, static_cast<double>(fit::knots - 1));
            const int left = std::min(static_cast<int>(position), fit::knots - 2);
            const auto* gains = fit::dynamics[selectedMode][band] + 2;
            const double gain = std::lerp(gains[left], gains[left + 1], position - left);
            const auto* phases = gains + fit::knots;
            const double phase = std::lerp(phases[left], phases[left + 1], position - left);
            double contribution = gain * dot(kernels[band + 1], audio)
                                + phase * dot(kernels[band + 9], audio);
#if defined(CAT22_BAND4_SPECTRAL_FIT)
            if (band == 3 && selectedMode != 2) {
                const auto& weights = fit::band4SpectralWeights[selectedMode];
                const auto& response = fit::band4SpectralKernels[selectedMode];
                const auto interpolate = [left, position](const auto& row) {
                    return std::lerp(row[left], row[left + 1], position - left);
                };
                const double context = std::clamp(std::log((band4High + 1e-7) / (band4Low + 1e-7)) / 3,
                                                  -1.0, 1.0);
                contribution += (interpolate(weights[0]) + context * interpolate(weights[1]))
                                * dot(response[0], audio);
                contribution += (interpolate(weights[2]) + context * interpolate(weights[3]))
                                * dot(response[1], audio);
            }
#endif
            output += contribution;
            if (contributions)
                (*contributions)[band] = contribution;
        }
        return output;
    }

private:
    struct Envelope { double fast{}, slow{}, attack{}, release{}; };

    template<std::size_t length>
    static double dot(const double (&weights)[length], const double* audio) noexcept {
        double result = 0;
        std::size_t i = 0;
#if defined(__AVX2__)
        static_assert(length % 16 == 0);
        auto a = _mm256_setzero_pd(), b = a, c = a, d = a;
        for (; i < length; i += 16) {
            a = _mm256_fmadd_pd(_mm256_loadu_pd(weights + i), _mm256_loadu_pd(audio + i), a);
            b = _mm256_fmadd_pd(_mm256_loadu_pd(weights + i + 4), _mm256_loadu_pd(audio + i + 4), b);
            c = _mm256_fmadd_pd(_mm256_loadu_pd(weights + i + 8), _mm256_loadu_pd(audio + i + 8), c);
            d = _mm256_fmadd_pd(_mm256_loadu_pd(weights + i + 12), _mm256_loadu_pd(audio + i + 12), d);
        }
        std::array<double, 4> lanes{};
        _mm256_storeu_pd(lanes.data(), _mm256_add_pd(_mm256_add_pd(a, b), _mm256_add_pd(c, d)));
        result = lanes[0] + lanes[1] + lanes[2] + lanes[3];
#endif
        for (; i < length; ++i)
            result += weights[i] * audio[i];
        return result;
    }

    std::array<double, 2 * fit::taps> history{};
    std::array<Envelope, 4> envelopes{};
#if defined(CAT22_BAND4_SPECTRAL_FIT)
    double band4Low{}, band4High{};
#endif
    int positions{};
    int selectedMode{};
};

}
