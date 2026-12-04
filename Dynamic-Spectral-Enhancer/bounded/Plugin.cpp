#include "Engine.h"

#include "base/source/fstreamer.h"
#include "pluginterfaces/vst/ivstparameterchanges.h"
#include "public.sdk/source/main/pluginfactory.h"
#include "public.sdk/source/vst/vstsinglecomponenteffect.h"

#include <array>
#include <cmath>

namespace dse::bounded {
using namespace Steinberg;
using namespace Steinberg::Vst;

static const FUID classId(0x2656D2F7, 0x17DE43CA, 0x914C25AB, 0xAB1C2710);

class Plugin final : public SingleComponentEffect {
public:
    static FUnknown* createInstance(void*) { return static_cast<IComponent*>(new Plugin); }

    tresult PLUGIN_API initialize(FUnknown* context) override {
        const auto result = SingleComponentEffect::initialize(context);
        if (result != kResultOk)
            return result;
        addAudioInput(STR16("Input"), SpeakerArr::kStereo);
        addAudioOutput(STR16("Output"), SpeakerArr::kStereo);
        parameters.addParameter(new RangeParameter(STR16("Input Drive"), inputTrim, STR16("%"), 0, 100, 50, 100));
        parameters.addParameter(new RangeParameter(STR16("Output Trim"), outputTrim, STR16("%"), 0, 100, 50, 100));
        auto* modes = new StringListParameter(STR16("Mode"), modeSelect);
        modes->appendString(STR16("Stock"));
        modes->appendString(STR16("Vocal Mod"));
        modes->appendString(STR16("Boom Mod"));
        parameters.addParameter(modes);
        return kResultOk;
    }

    tresult PLUGIN_API setBusArrangements(SpeakerArrangement* in, int32 inputs,
                                          SpeakerArrangement* out, int32 outputs) override {
        if (inputs != 1 || outputs != 1 || in[0] != out[0] ||
            (in[0] != SpeakerArr::kMono && in[0] != SpeakerArr::kStereo))
            return kResultFalse;
        return SingleComponentEffect::setBusArrangements(in, inputs, out, outputs);
    }

    tresult PLUGIN_API canProcessSampleSize(int32 size) override {
        return size == kSample32 || size == kSample64 ? kResultTrue : kResultFalse;
    }

    tresult PLUGIN_API setupProcessing(ProcessSetup& setup) override {
        if (setup.sampleRate != Engine::sampleRate)
            return kResultFalse;
        return SingleComponentEffect::setupProcessing(setup);
    }

    uint32 PLUGIN_API getLatencySamples() override { return Engine::latency; }
    tresult PLUGIN_API setProcessing(TBool) override { return kResultOk; }

    tresult PLUGIN_API setActive(TBool active) override {
        if (active) {
            for (auto& channel : channels)
                for (int mode = 0; mode < 3; ++mode)
                    channel[mode].reset(mode);
            inGain = requestedInGain = trim(values[inputTrim]);
            outGain = requestedOutGain = trim(values[outputTrim]);
            modeMix = {};
            modeMix[selectedMode()] = 1;
        }
        return SingleComponentEffect::setActive(active);
    }

    tresult PLUGIN_API setState(IBStream* stream) override {
        IBStreamer reader(stream, kLittleEndian);
        int32 version = 0;
        if (!reader.readInt32(version) || version != 1)
            return kResultFalse;
        std::array<double, 3> restored{};
        for (double& value : restored)
            if (!reader.readDouble(value) || !(value >= 0 && value <= 1))
                return kResultFalse;
        values = restored;
        requestedInGain = trim(values[inputTrim]);
        requestedOutGain = trim(values[outputTrim]);
        for (ParamID id = 0; id < values.size(); ++id)
            setParamNormalized(id, values[id]);
        return kResultOk;
    }

    tresult PLUGIN_API getState(IBStream* stream) override {
        IBStreamer writer(stream, kLittleEndian);
        if (!writer.writeInt32(1))
            return kResultFalse;
        for (double value : values)
            if (!writer.writeDouble(value))
                return kResultFalse;
        return kResultOk;
    }

    tresult PLUGIN_API process(ProcessData& data) override {
        std::array<Cursor, 3> changes{};
        if (data.inputParameterChanges) {
            for (int32 i = 0; i < data.inputParameterChanges->getParameterCount(); ++i) {
                auto* queue = data.inputParameterChanges->getParameterData(i);
                if (queue && queue->getParameterId() < changes.size())
                    changes[queue->getParameterId()].reset(queue);
            }
        }
        if (data.numInputs != 1 || data.numOutputs != 1 || data.numSamples == 0) {
            apply(changes, data.numSamples);
            return kResultOk;
        }
        auto& input = data.inputs[0];
        auto& output = data.outputs[0];
        if (input.numChannels != output.numChannels || input.numChannels < 1 || input.numChannels > 2)
            return kResultFalse;
        if (data.symbolicSampleSize == kSample64)
            render(input.channelBuffers64, output.channelBuffers64, input.numChannels, data.numSamples, changes);
        else
            render(input.channelBuffers32, output.channelBuffers32, input.numChannels, data.numSamples, changes);
        output.silenceFlags = 0;
        return kResultOk;
    }

private:
    enum : ParamID { inputTrim, outputTrim, modeSelect };
    struct Cursor {
        IParamValueQueue* queue{};
        int32 index{}, offset{};
        ParamValue value{};
        bool ready{};

        void advance() noexcept {
            ready = queue && index < queue->getPointCount() &&
                    queue->getPoint(index++, offset, value) == kResultTrue;
        }
        void reset(IParamValueQueue* points) noexcept { queue = points; advance(); }
    };

    static double trim(double normalized) noexcept {
        return std::pow(10.0, (48.0 * normalized - 24.0) / 20.0);
    }

    int selectedMode() const noexcept { return static_cast<int>(2 * values[modeSelect] + .5); }

    void apply(std::array<Cursor, 3>& changes, int32 sample) noexcept {
        for (std::size_t id = 0; id < changes.size(); ++id) {
            auto& change = changes[id];
            while (change.ready && change.offset <= sample) {
                const double value = change.value;
                if (value >= 0 && value <= 1) {
                    values[id] = value;
                    if (id == inputTrim)
                        requestedInGain = trim(value);
                    if (id == outputTrim)
                        requestedOutGain = trim(value);
                }
                change.advance();
            }
        }
    }

    template<class Sample>
    void render(Sample** input, Sample** output, int32 count, int32 length,
                std::array<Cursor, 3>& changes) noexcept {
        constexpr double voltsAtFullScale = 13.7980177831597;
        constexpr double smooth = .0045;
        for (int32 sample = 0; sample < length; ++sample) {
            apply(changes, sample);
            inGain += smooth * (requestedInGain - inGain);
            outGain += smooth * (requestedOutGain - outGain);
            const int selected = selectedMode();
            for (int mode = 0; mode < 3; ++mode)
                modeMix[mode] += smooth * ((mode == selected ? 1.0 : 0.0) - modeMix[mode]);
            for (int32 channel = 0; channel < count; ++channel) {
                const double incoming = input[channel][sample];
                const double voltage = (std::isfinite(incoming) ? incoming : 0.0) * voltsAtFullScale * inGain;
                double line = 0;
                for (int mode = 0; mode < 3; ++mode) {
                    // Keep all detector histories running. An inactive mode
                    // below -120 dB needs no audio convolution.
                    const bool audible = modeMix[mode] >= 1e-6;
                    line += modeMix[mode] * channels[channel][mode].tick(voltage, audible);
                }
                output[channel][sample] = static_cast<Sample>(outGain * line / voltsAtFullScale);
            }
        }
    }

    std::array<std::array<Engine, 3>, 2> channels{};
    std::array<double, 3> values{.5, .5, 0};
    std::array<double, 3> modeMix{1, 0, 0};
    double inGain{1}, outGain{1}, requestedInGain{1}, requestedOutGain{1};
};
}

using namespace Steinberg;
BEGIN_FACTORY_DEF("Kilgore", "", "")
DEF_CLASS2(INLINE_UID_FROM_FUID(dse::bounded::classId), PClassInfo::kManyInstances,
           kVstAudioEffectClass, "Dynamic Spectral Enhancer Validation", 0, "Fx|Dynamics",
           "0.1.0", kVstVersionString, dse::bounded::Plugin::createInstance)
END_FACTORY
