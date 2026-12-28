#include <juce_audio_utils/juce_audio_utils.h>
#include "engine.hpp"
#include <atomic>

class LabProcessor final : public juce::AudioProcessor {
    e26e27::Engine<ENGINE_MODE,VCA_VARIANCE> engine;
    juce::AudioProcessorValueTreeState state;
    std::atomic<float> meter{0.f};
    static juce::AudioProcessorValueTreeState::ParameterLayout makeLayout(){
        juce::AudioProcessorValueTreeState::ParameterLayout layout;
        auto floatParam=[&](const char* id,const char* name,float min,float max,float def){
            layout.add(std::make_unique<juce::AudioParameterFloat>(juce::ParameterID{id,1},name,juce::NormalisableRange<float>{min,max,.1f},def));
        };
        floatParam("threshold","Threshold (nominal dBFS)",-41,-11,-26);
        floatParam("makeup","Makeup (dB)",0,15,0);
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"ratio",1},"Ratio",juce::StringArray{"2:1","4:1","10:1","1.5:1"},1));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"attack",1},"Attack",juce::StringArray{"0.1 ms","0.3 ms","1 ms","3 ms","10 ms","30 ms"},3));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"release",1},"Release",juce::StringArray{"0.1 s","0.3 s","0.6 s","1.2 s","Auto"},4));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"mix",1},"Console mix amplifier",false));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"noise",1},"Circuit noise",true));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"bypass",1},"Bypass",false));
        return layout;
    }
    float get(const char* id) const{return state.getRawParameterValue(id)->load();}
e26e27::Parameters readParameters() const{e26e27::Parameters p;p.threshold=get("threshold");p.makeup=get("makeup");p.ratio=int(get("ratio"));p.attack=int(get("attack"));p.release=int(get("release"));p.bypass=get("bypass")>0.5f;p.noise=get("noise")>0.5f;p.mix=get("mix")>0.5f;return p;}
public:
    LabProcessor():AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::stereo(),true).withOutput("Output",juce::AudioChannelSet::stereo(),true)),state(*this,nullptr,"PARAMETERS",makeLayout()){}
    const juce::String getName() const override{return JucePlugin_Name;}
    void prepareToPlay(double rate,int) override{engine.reset(rate);engine.prime(readParameters());setLatencySamples(engine.latencySamples());}
    void releaseResources() override{}
    bool isBusesLayoutSupported(const BusesLayout& b) const override{
        return b.getMainInputChannelSet()==b.getMainOutputChannelSet()&&(b.getMainOutputChannelSet()==juce::AudioChannelSet::mono()||b.getMainOutputChannelSet()==juce::AudioChannelSet::stereo());
    }
    void processBlock(juce::AudioBuffer<float>& buf,juce::MidiBuffer&) override{
        juce::ScopedNoDenormals noDenormals;
        auto p=readParameters();
        if(buf.getNumChannels()<1)return;
        auto* l=buf.getWritePointer(0);auto* r=buf.getNumChannels()>1?buf.getWritePointer(1):nullptr;
        for(int i=0;i<buf.getNumSamples();++i){float a=l[i],b=r?r[i]:a;engine.process(a,b,p);l[i]=a;if(r)r[i]=b;}
        meter.store(p.bypass?0.f:float(engine.reduction()),std::memory_order_relaxed);
    }
    bool acceptsMidi()const override{return false;} bool producesMidi()const override{return false;}
    bool isMidiEffect()const override{return false;} double getTailLengthSeconds()const override{return 0.;}
    int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{}
    const juce::String getProgramName(int)override{return {};}void changeProgramName(int,const juce::String&)override{}
    bool hasEditor()const override{return true;}
    juce::AudioProcessorEditor* createEditor()override;
    juce::AudioProcessorValueTreeState& parameters(){return state;}
    float gainReduction() const{return meter.load(std::memory_order_relaxed);}
    void getStateInformation(juce::MemoryBlock& dest)override{auto xml=state.copyState().createXml();copyXmlToBinary(*xml,dest);}
    void setStateInformation(const void* bytes,int size)override{auto xml=getXmlFromBinary(bytes,size);if(xml&&xml->hasTagName(state.state.getType()))state.replaceState(juce::ValueTree::fromXml(*xml));}
};
class LabEditor final : public juce::AudioProcessorEditor, private juce::Timer {
    LabProcessor& p;
    using VA=juce::AudioProcessorValueTreeState;
    juce::Slider threshold,makeup;
    juce::ComboBox ratio,attack,release;
    juce::ToggleButton noise{"Noise"},mix{"Mix amp"},bypass{"Bypass"};
    std::unique_ptr<VA::SliderAttachment> tA,mA;
    std::unique_ptr<VA::ComboBoxAttachment> rA,aA,reA;
    std::unique_ptr<VA::ButtonAttachment> nA,miA,bA;
    float gr=0;
    void timerCallback() override {gr=p.gainReduction();repaint(20,57,getWidth()-40,45);}
public:
    explicit LabEditor(LabProcessor& owner):AudioProcessorEditor(owner),p(owner){
        for(auto* s:{&threshold,&makeup}){
            s->setSliderStyle(juce::Slider::RotaryHorizontalVerticalDrag);
            s->setTextBoxStyle(juce::Slider::TextBoxBelow,false,76,24);
            s->setColour(juce::Slider::rotarySliderFillColourId,juce::Colour(0xff59c3b6));
            addAndMakeVisible(*s);
        }
        ratio.addItemList({"2:1","4:1","10:1","1.5:1"},1);
        attack.addItemList({"0.1 ms","0.3 ms","1 ms","3 ms","10 ms","30 ms"},1);
        release.addItemList({"0.1 s","0.3 s","0.6 s","1.2 s","Auto"},1);
        for(auto* b:{&ratio,&attack,&release})addAndMakeVisible(*b);
        for(auto* b:{&noise,&mix,&bypass})addAndMakeVisible(*b);
        auto& st=p.parameters();
        tA=std::make_unique<VA::SliderAttachment>(st,"threshold",threshold);
        mA=std::make_unique<VA::SliderAttachment>(st,"makeup",makeup);
        rA=std::make_unique<VA::ComboBoxAttachment>(st,"ratio",ratio);
        aA=std::make_unique<VA::ComboBoxAttachment>(st,"attack",attack);
        reA=std::make_unique<VA::ComboBoxAttachment>(st,"release",release);
        nA=std::make_unique<VA::ButtonAttachment>(st,"noise",noise);
        miA=std::make_unique<VA::ButtonAttachment>(st,"mix",mix);
        bA=std::make_unique<VA::ButtonAttachment>(st,"bypass",bypass);
        setSize(600,270);startTimerHz(30);
    }
    ~LabEditor() override {stopTimer();}
    void resized() override{
        threshold.setBounds(18,126,120,112);makeup.setBounds(462,126,120,112);
        ratio.setBounds(152,143,92,30);attack.setBounds(254,143,92,30);release.setBounds(356,143,92,30);
        noise.setBounds(152,199,90,30);mix.setBounds(254,199,100,30);bypass.setBounds(356,199,100,30);
    }
    void paint(juce::Graphics& g)override{
        g.fillAll(juce::Colour(0xff18242b));
        g.setColour(juce::Colour(0xffe0ecec));g.setFont(22.f);
        g.drawText(p.getName(),20,12,getWidth()-40,29,juce::Justification::centredLeft);
        g.setFont(12.f);g.setColour(juce::Colour(0xffa7bdc1));
        g.drawText("STEREO BUS DYNAMICS",20,39,240,17,juce::Justification::centredLeft);
        g.drawText("GAIN REDUCTION  "+juce::String(gr,1)+" dB",330,39,250,17,juce::Justification::centredRight);
        auto r=juce::Rectangle<float>(20,65,560,15);
        g.setColour(juce::Colour(0xff0c151a));g.fillRoundedRectangle(r,4);
        g.setColour(juce::Colour(0xff59c3b6));g.fillRoundedRectangle(r.withWidth(r.getWidth()*juce::jlimit(0.f,1.f,gr/20.f)),4);
        g.setColour(juce::Colour(0xffa7bdc1));
        for(int i=0;i<=4;i++)g.drawText(juce::String(i*5),20+i*140-8,82,20,18,juce::Justification::centred);
        const char* names[]={"THRESHOLD","RATIO","ATTACK","RELEASE","MAKEUP"};
        int xs[]={18,152,254,356,462},ws[]={120,92,92,92,120};
        for(int i=0;i<5;i++)g.drawText(names[i],xs[i],110,ws[i],18,juce::Justification::centred);
        g.drawText("Nominal calibration: +18 dBu = 0 dBFS",20,244,560,18,juce::Justification::centred);
    }
};
juce::AudioProcessorEditor* LabProcessor::createEditor(){return new LabEditor(*this);}
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new LabProcessor();}
