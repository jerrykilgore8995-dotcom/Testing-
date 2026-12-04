#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "public.sdk/source/vst/hosting/hostclasses.h"
#include "public.sdk/source/vst/hosting/module.h"
#include "public.sdk/source/vst/hosting/parameterchanges.h"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iostream>
#include <numbers>
#include <string>

int main(int argc, char** argv) {
    using namespace Steinberg;
    using namespace Steinberg::Vst;
    if (argc != 2) {
        std::cerr << "Usage: Cat22BoundedHostStress path-to-vst3\n";
        return 2;
    }
    std::string error;
    auto module = VST3::Hosting::Module::create(argv[1], error);
    if (!module) {
        std::cerr << error << '\n';
        return 3;
    }
    const auto& factory = module->getFactory();
    const auto classes = factory.classInfos();
    if (classes.empty())
        return 3;
    auto component = factory.createInstance<IComponent>(classes[0].ID());
    if (!component)
        return 3;
    FUnknownPtr<IAudioProcessor> processor(component.get());
    if (!processor)
        return 3;
    constexpr int frames = 512;
    constexpr int blocks = 192;
    constexpr double rate = 44100;
    HostApplication host;
    ProcessSetup setup{kRealtime, kSample64, frames, rate};
    SpeakerArrangement stereo = SpeakerArr::kStereo;
    if (component->initialize(&host) != kResultOk ||
        processor->setBusArrangements(&stereo, 1, &stereo, 1) != kResultOk ||
        processor->setupProcessing(setup) != kResultOk ||
        component->activateBus(kAudio, kInput, 0, true) != kResultOk ||
        component->activateBus(kAudio, kOutput, 0, true) != kResultOk ||
        component->setActive(true) != kResultOk)
        return 3;
    processor->setProcessing(true);

    std::array<std::array<double, frames>, 2> audio{}, rendered{};
    std::array<Sample64*, 2> in{audio[0].data(), audio[1].data()};
    std::array<Sample64*, 2> out{rendered[0].data(), rendered[1].data()};
    AudioBusBuffers input, output;
    input.numChannels = output.numChannels = 2;
    input.channelBuffers64 = in.data();
    output.channelBuffers64 = out.data();
    ParameterChanges changes;
    changes.setMaxParameters(3);
    ProcessData data;
    data.processMode = kRealtime;
    data.symbolicSampleSize = kSample64;
    data.numSamples = frames;
    data.numInputs = data.numOutputs = 1;
    data.inputs = &input;
    data.outputs = &output;
    data.inputParameterChanges = &changes;

    std::array<double, blocks> timings{};
    double peak = 0;
    for (int block = 0; block < blocks; ++block) {
        changes.clearQueue();
        if (block % 64 == 0) {
            int32 index = 0;
            changes.addParameterData(2, index)->addPoint(0, (block / 64) * .5, index);
        }
        for (int channel = 0; channel < 2; ++channel) {
            for (int i = 0; i < frames; ++i) {
                const double t = (block * frames + i) * 2 * std::numbers::pi / rate;
                const double wave = .013 * std::sin(100*t + channel) + .009 * std::sin(850*t)
                                  + .007 * std::sin(5000*t + channel) + .004 * std::sin(15000*t);
                audio[channel][i] = block % 64 < 8 ? 0 : wave * (block % 64 < 40 ? 1 : 8);
            }
        }
        const auto start = std::chrono::steady_clock::now();
        if (processor->process(data) != kResultOk)
            return 4;
        timings[block] = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - start).count();
        for (const auto& channel : rendered)
            for (double sample : channel) {
                if (!std::isfinite(sample))
                    return 4;
                peak = std::max(peak, std::abs(sample));
            }
    }
    const auto latency = processor->getLatencySamples();
    processor->setProcessing(false);
    component->setActive(false);
    component->terminate();
    std::sort(timings.begin(), timings.end());
    std::cout << "sample_rate_hz,frames,channels,blocks,p50_ms,p99_ms,max_ms,peak,latency_samples\n"
              << rate << ',' << frames << ",2," << blocks << ',' << timings[blocks/2] << ','
              << timings[static_cast<std::size_t>(std::ceil(.99*blocks))-1] << ',' << timings.back()
              << ',' << peak << ',' << latency << '\n';
    return peak > 0 && timings.back() <= 11.6 ? 0 : 5;
}
