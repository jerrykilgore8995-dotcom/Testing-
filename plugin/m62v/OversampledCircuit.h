#pragma once

#include "Circuit.h"
#include <array>
#include <cstddef>

namespace m62v
{
template <std::size_t samples>
class SampleDelay
{
public:
    double push(double x)
    {
        const auto y = data[position];
        data[position] = x;
        position = (position + 1) % samples;
        return y;
    }

private:
    std::array<double, samples> data{};
    std::size_t position = 0;
};

class OversampledCircuit
{
public:
    static constexpr int latency = 50;

    void prepare(double sampleRate, Port port)
    {
        core.prepare(2.0 * sampleRate, port);
        input = {};
        outputOdd = {};
        outputEven = {};
    }

    void setDistance(int position) { core.setDistance(position); }
    void setInputLevel(double level) { core.setInputLevel(level); }
    double controlVolts() const { return core.controlVolts(); }
    auto failures() const { return core.failures(); }

    double tick(double x)
    {
        const auto middle = input.push(x);
        const double even = core.tick(middle);
        const double odd = core.tick(2.0 * input.convolve());
        const double y = 0.5 * outputEven.push(even) + outputOdd.convolve();
        outputOdd.push(odd);
        return y;
    }

private:
    // The 101-tap Kaiser halfband has one even tap at its centre.
    // The odd polyphase branch has 50 symmetric taps. Each resampling
    // filter adds 25 host samples of delay.
    class Halfband
    {
    public:
        double push(double x)
        {
            const auto middle = values[pos + 24];
            pos = (pos + 49) % 50;
            values[pos] = values[pos + 50] = x;
            return middle;
        }

        double convolve() const
        {
            const auto* samples = values.data() + pos;
            double total = 0.0;
            for (std::size_t i = 0; i < weights.size(); ++i)
                total += weights[i] * (samples[i] + samples[49-i]);
            return total;
        }

    private:
        static constexpr std::array<double, 25> weights{
             0.0000596111934437559, -0.00012140089153688397,
             0.00021346076155737088, -0.00034422281079485518,
             0.00052336030379490476, -0.00076185511566736368,
             0.0010720915525941771, -0.0014680017433552979,
             0.0019652998764937992, -0.0025818608804052713,
             0.0033383278699246916, -0.0042590795911523751,
             0.0053737688740561305, -0.0067197845498691766,
             0.0083462514359715616, -0.010320693257287322,
             0.012740534109562511, -0.015753926406273086,
             0.0195999086591131, -0.02469243926025633,
             0.031816484135288252, -0.04266016831173685,
             0.06162383634521635, -0.10486472224315173,
             0.31787521994446993
        };
        std::array<double, 100> values{};
        std::size_t pos = 0;
    };

    Circuit core;
    Halfband input, outputOdd;
    SampleDelay<25> outputEven;
};
}
