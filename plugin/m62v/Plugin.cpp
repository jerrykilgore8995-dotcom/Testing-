#include "Circuit.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <memory>

namespace
{
using namespace juce;
using State = AudioProcessorValueTreeState;
using Float = AudioParameterFloat;
using Choice = AudioParameterChoice;

State::ParameterLayout parameters()
{
    State::ParameterLayout layout;
    layout.add(std::make_unique<Float>(ParameterID{"level", 1}, "Input Level",
                   NormalisableRange<float>{0, 10, 0.01f}, 5.0f),
               std::make_unique<Choice>(ParameterID{"distance", 1}, "Distance Selector",
                   StringArray{"6 inches", "12 inches", "18 inches"}, 1),
               std::make_unique<AudioParameterBool>(ParameterID{"master", 1}, "Master Bypass", false),
               std::make_unique<Choice>(ParameterID{"calibration", 1}, "Converter Reference",
                   StringArray{"UMC1820 / ADA8200 DAC (+16 dBu)", "UMC1820 nominal line input (+11 dBu)",
                               "ADA8200 nominal line input (+26 dBu)"}, 0),
               std::make_unique<Choice>(ParameterID{"input", 1}, "Input Impedance",
                   StringArray{"Low (balanced)", "High (unbalanced)"}, 0),
               std::make_unique<Choice>(ParameterID{"output", 1}, "Output",
                   StringArray{"Low mic", "High mic", "Aux"}, 0),
               std::make_unique<Choice>(ParameterID{"load", 1}, "Output Termination",
                   StringArray{"10 kOhm", "20 kOhm", "33 kOhm", "47 kOhm"}, 0),
               std::make_unique<Float>(ParameterID{"pad", 1}, "Virtual Input Pad (dB)",
                   NormalisableRange<float>{-70, -15, 0.1f}, -50.0f),
               std::make_unique<Float>(ParameterID{"trim", 1}, "DAW Return Trim (dB)",
                   NormalisableRange<float>{-30, 24, 0.1f}, 0.0f));
    return layout;
}

class Processor final : public AudioProcessor
{
public:
    Processor()
        : AudioProcessor(BusesProperties().withInput("Input", AudioChannelSet::stereo(), true)
                                          .withOutput("Output", AudioChannelSet::stereo(), true)),
          state(*this, nullptr, "M62V", parameters())
    {
        level = state.getRawParameterValue("level");
        distance = state.getRawParameterValue("distance");
        calibration = state.getRawParameterValue("calibration");
        input = state.getRawParameterValue("input");
        output = state.getRawParameterValue("output");
        load = state.getRawParameterValue("load");
        pad = state.getRawParameterValue("pad");
        trim = state.getRawParameterValue("trim");
        bypass = state.getParameter("master");
    }

    const String getName() const override { return "M62V Audio Level Controller"; }
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    bool isMidiEffect() const override { return false; }
    double getTailLengthSeconds() const override { return 2.0; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const String getProgramName(int) override { return {}; }
    void changeProgramName(int, const String&) override {}
    AudioProcessorParameter* getBypassParameter() const override { return bypass; }

    bool isBusesLayoutSupported(const BusesLayout& buses) const override
    {
        const auto channels = buses.getMainInputChannelSet();
        return channels == buses.getMainOutputChannelSet()
             && (channels == AudioChannelSet::mono() || channels == AudioChannelSet::stereo());
    }

    void prepareToPlay(double rate, int) override
    {
        sampleRate = rate;
        // Prepare every rear-panel path outside the audio callback. Only the
        // selected path is evaluated as each channel's audio comes through.
        constexpr std::array<double,4> loads{10000.0, 20000.0, 33000.0, 47000.0};
        for (std::size_t in = 0; in < paths.size(); ++in)
            for (std::size_t out = 0; out < paths[in].size(); ++out)
                for (std::size_t term = 0; term < loads.size(); ++term)
                    for (auto& channel : paths[in][out][term])
                        channel.prepare(rate, {in == 0 ? 150.0 : 75.0, loads[term], 1, in == 0, int(out)});
        activeInput = int(input->load());
        activeOutput = int(output->load());
        activeLoad = int(load->load());
        drive.reset(rate, 0.015);
        makeup.reset(rate, 0.015);
        dial.reset(rate, 0.015);
        wet.reset(rate, 0.004);
        drive.setCurrentAndTargetValue(driveVolts(activeInput));
        makeup.setCurrentAndTargetValue(returnGain(activeOutput));
        dial.setCurrentAndTargetValue(level->load());
        wet.setCurrentAndTargetValue(bypass->getValue() < 0.5f ? 1.0 : 0.0);
        lastWet.fill(0.0);
        previousWet.fill(0.0);
        switchFade = 0;
    }

    void releaseResources() override {}
    using AudioProcessor::processBlock;
    using AudioProcessor::processBlockBypassed;

    void processBlock(AudioBuffer<float>& buffer, MidiBuffer&) override
    {
        render(buffer, bypass->getValue() >= 0.5f);
    }

    void processBlockBypassed(AudioBuffer<float>& buffer, MidiBuffer&) override { render(buffer, true); }

    bool hasEditor() const override { return true; }
    AudioProcessorEditor* createEditor() override;

    void getStateInformation(MemoryBlock& block) override
    {
        if (auto xml = state.copyState().createXml())
            copyXmlToBinary(*xml, block);
    }

    void setStateInformation(const void* data, int bytes) override
    {
        if (auto xml = getXmlFromBinary(data, bytes))
            if (xml->hasTagName(state.state.getType()))
                state.replaceState(ValueTree::fromXml(*xml));
    }

    State state;

private:
    double reference() const
    {
        constexpr std::array<double,3> refs{16., 11., 26.};
        return m62v::Circuit::rmsAtFullScale(refs[std::size_t(calibration->load())]);
    }

    double driveVolts(int in) const
    {
        // Hi mode bypasses the 1:10 transformer, so move the virtual pad
        // reference by the same 20 dB while preserving the different loading.
        return std::sqrt(2.0) * reference()
             * Decibels::decibelsToGain(double(pad->load()) + (in == 1 ? 20.0 : 0.0), -120.0);
    }

    double returnGain(int out) const
    {
        constexpr std::array<double,3> nominalMakeup{76., 56., -2.};
        return Decibels::decibelsToGain(nominalMakeup[std::size_t(out)] + trim->load())
               / (std::sqrt(2.0) * reference());
    }

    void render(AudioBuffer<float>& buffer, bool isBypassed)
    {
        ScopedNoDenormals flag;
        const int nextInput = int(input->load()), nextOutput = int(output->load()), nextLoad = int(load->load());
        if (nextInput != activeInput || nextOutput != activeOutput || nextLoad != activeLoad)
        {
            previousWet = lastWet;
            switchFade = std::max(1, int(sampleRate * 0.004));
            activeInput = nextInput;
            activeOutput = nextOutput;
            activeLoad = nextLoad;
            drive.setCurrentAndTargetValue(driveVolts(activeInput));
            makeup.setCurrentAndTargetValue(returnGain(activeOutput));
        }
        auto& path = paths[std::size_t(activeInput)][std::size_t(activeOutput)][std::size_t(activeLoad)];
        const int position = int(distance->load());
        for (auto& c : path) c.setDistance(position);
        wet.setTargetValue(isBypassed ? 0.0 : 1.0);
        drive.setTargetValue(driveVolts(activeInput));
        makeup.setTargetValue(returnGain(activeOutput));
        dial.setTargetValue(level->load());
        const int length = buffer.getNumSamples();
        const int channels = std::min(getTotalNumInputChannels(), buffer.getNumChannels());
        for (int i=0; i<length; ++i)
        {
            const double amount = wet.getNextValue();
            const double in = drive.getNextValue();
            const double out = makeup.getNextValue();
            const double inputLevel = dial.getNextValue();
            const double transition = switchFade > 0 ? switchFade / (sampleRate * 0.004) : 0.0;
            if (switchFade > 0) --switchFade;
            for (int channel=0; channel<channels; ++channel)
            {
                float* samples = buffer.getWritePointer(channel);
                const double dry = samples[i];
                auto& c = path[std::size_t(channel)];
                c.setInputLevel(inputLevel);
                const double processed = c.tick(dry * in) * out;
                lastWet[std::size_t(channel)] = processed + transition * (previousWet[std::size_t(channel)] - processed);
                samples[i] = float(dry + (lastWet[std::size_t(channel)] - dry) * amount);
            }
        }
        for (int channel=channels; channel<buffer.getNumChannels(); ++channel)
            buffer.clear(channel, 0, length);
    }

    std::array<std::array<std::array<std::array<m62v::Circuit, 2>, 4>, 3>, 2> paths;
    std::array<double, 2> lastWet{}, previousWet{};
    std::atomic<float> *level{}, *distance{}, *calibration{}, *input{}, *output{}, *load{}, *pad{}, *trim{};
    RangedAudioParameter* bypass{};
    SmoothedValue<double> drive, makeup, dial, wet;
    double sampleRate = 44100.0;
    int activeInput = 0, activeOutput = 0, activeLoad = 0, switchFade = 0;
};

class PanelLook final : public LookAndFeel_V4
{
public:
    void drawRotarySlider(Graphics& g, int x, int y, int w, int h, float value,
                          float start, float end, Slider&) override
    {
        const float diameter = float(std::min(w, h)) - 8.0f;
        auto bounds = Rectangle<float>(diameter, diameter).withCentre(
            {float(x) + 0.5f * float(w), float(y) + 0.5f * float(h)});
        const auto p = bounds.getCentre();
        const auto r = bounds.getWidth() * 0.5f;
        g.setColour(Colours::black.withAlpha(0.20f));
        g.fillEllipse(bounds.translated(1.4f, 2.8f).expanded(1.0f));
        g.setGradientFill(ColourGradient(Colour(0xff4a4b49), p.x-r, p.y-r,
                                          Colour(0xff10100f), p.x+r, p.y+r, false));
        g.fillEllipse(bounds);
        g.setColour(Colour(0xff111212));
        g.drawEllipse(bounds, 1.2f);
        const float angle = value * (end-start);
        for (int i=0;i<60;++i)
        {
            const float a = MathConstants<float>::twoPi * float(i) / 60.0f;
            g.setColour(i % 2 ? Colour(0xff151616) : Colour(0xff4c4d4a));
            g.drawLine(p.x + std::sin(a)*r*.91f,p.y - std::cos(a)*r*.91f,
                       p.x + std::sin(a)*r*.98f,p.y - std::cos(a)*r*.98f,0.7f);
        }
        g.setColour(Colour(0xff262725));
        g.drawEllipse(bounds.reduced(r*.22f), 0.9f);
        g.setFont(FontOptions(9.2f, Font::bold));
        for (int i=0;i<=10;++i)
        {
            const float a = angle - (end-start)*float(i)*0.1f;
            const auto at = p + Point<float>(std::sin(a), -std::cos(a)) * (r*.72f);
            g.setColour(Colour(0xffe9e8e2));
            g.drawText(String(i), Rectangle<float>(14.0f, 12.0f).withCentre(at),
                       Justification::centred, false);
        }
    }
};

class SlideButton final : public Button
{
public:
    SlideButton(const String& name, bool isVertical, int position)
        : Button(name), vertical(isVertical), index(position) {}

    void setPosition(int position)
    {
        if (index != position) { index = position; repaint(); }
    }

    void paintButton(Graphics& g, bool, bool) override
    {
        auto plate = getLocalBounds().toFloat().reduced(vertical ? 4.0f : 2.0f,
                                                         vertical ? 2.0f : 4.0f);
        g.setColour(Colour(0xff777772));
        g.fillRoundedRectangle(plate.expanded(1.0f), 1.5f);
        g.setColour(Colour(0xff292929));
        g.fillRoundedRectangle(plate, 1.0f);
        Rectangle<float> tab;
        if (vertical)
            tab = {plate.getX()+2.0f, plate.getY()+1.0f+float(index)*14.0f, plate.getWidth()-4.0f, 15.0f};
        else
            tab = {plate.getX()+2.0f+float(index)*14.0f, plate.getY()+1.0f, 18.0f, plate.getHeight()-2.0f};
        g.setGradientFill(ColourGradient(Colour(0xff5c5a56),tab.getTopLeft(),
                                          Colour(0xff151515),tab.getBottomRight(),false));
        g.fillRoundedRectangle(tab, 1.5f);
        g.setColour(Colour(0xff898783));
        if (vertical)
            for (int i=3;i<13;i+=3) g.drawHorizontalLine(int(tab.getY())+i,tab.getX()+2,tab.getRight()-2);
        else
            for (int i=4;i<16;i+=3) g.drawVerticalLine(int(tab.getX())+i,tab.getY()+2,tab.getBottom()-2);
    }

private:
    const bool vertical;
    int index;
};

class Editor final : public AudioProcessorEditor, private Timer
{
public:
    explicit Editor(Processor& proc)
        : AudioProcessorEditor(proc), state(proc.state),
          levelAttachment(state,"level",level)
    {
        setSize(740, 155);
        level.setName("Input Level");
        level.setTooltip("Input Level. Double-click to return to 5.");
        level.setSliderStyle(Slider::RotaryHorizontalVerticalDrag);
        level.setTextBoxStyle(Slider::NoTextBox,false,0,0);
        level.setRotaryParameters(MathConstants<float>::pi * 1.20f,
                                  MathConstants<float>::pi * 2.80f, true);
        level.setDoubleClickReturnValue(true, 5.0);
        level.setLookAndFeel(&look);
        addAndMakeVisible(level);
        addAndMakeVisible(distance);
        addAndMakeVisible(master);
        addAndMakeVisible(setup);
        distance.setTooltip("Distance Selector. Click a marking or cycle through the three positions.");
        master.setTooltip("Master Control. Click to toggle DAW bypass.");
        setup.setName("Rear panel and DAW calibration");
        setup.setTooltip("Rear panel and DAW calibration");
        setup.setColour(TextButton::buttonColourId, Colours::transparentBlack);
        setup.setColour(ComboBox::outlineColourId, Colours::transparentBlack);
        setup.onClick = [this] { showRear(!rear.isVisible()); };
        distance.onClick = [this]
        {
            write("distance", float((int(read("distance")) + 1) % 3));
        };
        master.onClick = [this] { write("master",read("master") < 0.5f ? 1.0f : 0.0f); };
        for (std::size_t i=0;i<labels.size();++i)
        {
            auto& b = labels[i];
            b.setName(StringArray{"6 inches or less", "12 inches", "18 inches or more"}[int(i)]);
            b.setColour(TextButton::buttonColourId, Colours::transparentBlack);
            b.setColour(ComboBox::outlineColourId, Colours::transparentBlack);
            b.onClick = [this,i] { write("distance", float(i)); };
            addAndMakeVisible(b);
        }
        addChildComponent(rear);
        setupRear();
        timerCallback();
        startTimerHz(24);
    }

    ~Editor() override { level.setLookAndFeel(nullptr); }

    void paint(Graphics& g) override
    {
        g.fillAll(Colour(0xff242421));
        g.setGradientFill(ColourGradient(Colour(0xffddddda), 0, 10,
                                          Colour(0xffb9b9b3), 0, 153, false));
        g.fillRect(10, 6, getWidth()-20, 143);
        for (int y=9;y<147;y+=2)
        {
            const float alpha = (y % 6 == 1) ? 0.051f : 0.025f;
            g.setColour(Colours::white.withAlpha(alpha));
            g.drawHorizontalLine(y, 11.0f, 729.0f);
        }
        g.setColour(Colour(0xff8a8981));
        g.drawRect(10, 6, 720, 143);

        auto label = [&](const String& text, int x, int y, int w, int h, float pt)
        {
            g.setColour(Colour(0xff232421));
            g.setFont(Font(FontOptions(pt, Font::bold)).withExtraKerningFactor(0.075f));
            g.drawText(text,x,y,w,h,Justification::centred);
        };
        label("AUDIO LEVEL CONTROLLER",428,17,198,19,10.5f);
        label("INPUT LEVEL",49,116,90,15,9.0f);
        label("DISTANCE SELECTOR",297,110,143,16,9.0f);
        label("6\" OR LESS",285,85,64,13,7.8f);
        label("12\"",349,85,41,13,7.8f);
        label("18\" OR MORE",390,85,78,13,7.8f);
        label("LEVEL LOC",630,48,65,12,8.5f);
        label("BYPASS",635,76,57,12,8.5f);
        label("MASTER",666,107,59,12,8.5f);
        label("CONTROL",666,119,59,12,8.5f);

        g.setColour(Colour(0xff292925));
        Path pointer;
        pointer.startNewSubPath(91.0f,27.0f);
        pointer.lineTo(97.0f,27.0f);
        pointer.lineTo(94.0f,32.0f);
        pointer.closeSubPath();
        g.fillPath(pointer);
        g.drawLine(337,68,329,83,0.8f);
        g.drawLine(400,68,408,83,0.8f);
        g.drawLine(369,70,369,84,0.8f);
        for (const auto at : {Point<float>{331,64}, Point<float>{407,64},
                              Point<float>{704,41}, Point<float>{704,90}})
        {
            g.setColour(Colour(0xff81817c));
            g.fillEllipse(Rectangle<float>(4.2f,4.2f).withCentre(at));
            g.setColour(Colour(0xff43433f));
            g.drawLine(at.x-1.1f,at.y-0.6f,at.x+1.1f,at.y+0.6f,0.65f);
        }
    }

    void resized() override
    {
        level.setBounds(43,30,102,86);
        distance.setBounds(339,53,60,22);
        master.setBounds(690,47,29,38);
        setup.setBounds(426,15,202,23);
        labels[0].setBounds(285,82,64,20);
        labels[1].setBounds(349,82,41,20);
        labels[2].setBounds(390,82,78,20);
        rear.setBounds(13,9,714,137);
    }

private:
    struct Rear final : Component
    {
        void paint(Graphics& g) override
        {
            g.fillAll(Colour(0xff292a29));
        }
    };

    void timerCallback() override
    {
        distance.setPosition(int(read("distance")));
        master.setPosition(int(read("master")));
    }

    float read(const char* id) const { return state.getRawParameterValue(id)->load(); }
    void write(const char* id, float value)
    {
        auto* parameter = state.getParameter(id);
        parameter->beginChangeGesture();
        parameter->setValueNotifyingHost(parameter->convertTo0to1(value));
        parameter->endChangeGesture();
        timerCallback();
    }

    void showRear(bool visible)
    {
        rear.setVisible(visible);
        if (visible) rear.toFront(true);
    }

    void setupRear()
    {
        const std::array<const char*,4> ids{"calibration","input","output","load"};
        const std::array<const char*,4> titles{"Converter reference","Input impedance","Output path","Output load"};
        const std::array<int,4> xs{16,283,437,574};
        const std::array<int,4> ws{250,138,120,123};
        for (std::size_t i=0;i<ids.size();++i)
        {
            auto& c = rearBoxes[i];
            auto* p = dynamic_cast<AudioParameterChoice*>(state.getParameter(ids[i]));
            c.addItemList(p->choices,1);
            c.setName(titles[i]);
            c.setBounds(xs[i],35,ws[i],25);
            rear.addAndMakeVisible(c);
            auto& title = rearLabels[i];
            title.setText(titles[i],dontSendNotification);
            title.setBounds(xs[i],13,ws[i],20);
            rear.addAndMakeVisible(title);
            boxAttachments[i] = std::make_unique<State::ComboBoxAttachment>(state,ids[i],c);
        }
        for (std::size_t i=0;i<rearSliders.size();++i)
        {
            auto& s = rearSliders[i];
            const auto* title = i == 0 ? "Virtual input pad" : "DAW return trim";
            const auto* id = i == 0 ? "pad" : "trim";
            const int x = 16 + 322 * int(i);
            s.setSliderStyle(Slider::LinearHorizontal);
            s.setTextBoxStyle(Slider::TextBoxRight,false,62,20);
            s.setTextValueSuffix(" dB");
            s.setName(title);
            rearLabels[i+4].setText(title,dontSendNotification);
            rearLabels[i+4].setBounds(x,68,220,19);
            rear.addAndMakeVisible(rearLabels[i+4]);
            s.setBounds(x,90,283,24);
            rear.addAndMakeVisible(s);
            sliderAttachments[i] = std::make_unique<State::SliderAttachment>(state,id,s);
        }
        close.setButtonText("Front panel");
        close.setBounds(615,91,83,23);
        close.onClick = [this] { showRear(false); };
        rear.addAndMakeVisible(close);
    }

    State& state;
    PanelLook look;
    Slider level;
    SlideButton distance{"Distance Selector",false,1}, master{"Master Control",true,0};
    TextButton setup;
    std::array<TextButton,3> labels;
    State::SliderAttachment levelAttachment;
    TooltipWindow tooltips{this, 700};
    Rear rear;
    TextButton close;
    std::array<ComboBox,4> rearBoxes;
    std::array<Label,6> rearLabels;
    std::array<Slider,2> rearSliders;
    std::array<std::unique_ptr<State::ComboBoxAttachment>,4> boxAttachments;
    std::array<std::unique_ptr<State::SliderAttachment>,2> sliderAttachments;
};

AudioProcessorEditor* Processor::createEditor() { return new Editor(*this); }
}

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new Processor(); }
