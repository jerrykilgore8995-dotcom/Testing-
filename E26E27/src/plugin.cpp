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
    void processBlockBypassed(juce::AudioBuffer<float>& buf,juce::MidiBuffer&) override{
        juce::ScopedNoDenormals noDenormals;
        auto q=readParameters();q.bypass=true;
        if(buf.getNumChannels()<1)return;
        auto* l=buf.getWritePointer(0);auto* r=buf.getNumChannels()>1?buf.getWritePointer(1):nullptr;
        for(int i=0;i<buf.getNumSamples();++i){float a=l[i],b=r?r[i]:a;engine.process(a,b,q);l[i]=a;if(r)r[i]=b;}
        meter.store(0.f,std::memory_order_relaxed);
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
// Original panel design: independent instrument-style layout, not a
// recreation of any proprietary plugin interface or branded faceplate.
class PanelLook final : public juce::LookAndFeel_V4 {
public:
    PanelLook(){
        setColour(juce::Slider::textBoxTextColourId,juce::Colour(0xffefe4cf));
        setColour(juce::Slider::textBoxBackgroundColourId,juce::Colour(0xff20262a));
        setColour(juce::Slider::textBoxOutlineColourId,juce::Colour(0xff444e52));
        setColour(juce::ToggleButton::textColourId,juce::Colour(0xffe2e0d9));
        setColour(juce::ToggleButton::tickColourId,juce::Colour(0xffd8a66b));
        setColour(juce::ToggleButton::tickDisabledColourId,juce::Colour(0xff6f797e));
    }
    void drawRotarySlider(juce::Graphics& g,int x,int y,int width,int height,float pos,
                          float start,float end,juce::Slider&) override {
        auto b=juce::Rectangle<float>(float(x),float(y),float(width),float(height)).reduced(7);
        float cx=b.getCentreX(),cy=b.getCentreY(),r=juce::jmin(b.getWidth(),b.getHeight())*.40f;
        for(int t=0;t<=20;++t){
            float a=start+(end-start)*t/20.f;
            auto v=juce::Point<float>(std::sin(a),-std::cos(a));
            g.setColour(t%5==0?juce::Colour(0xffa3a6a4):juce::Colour(0xff555e64));
            g.drawLine(cx+v.x*(r+5),cy+v.y*(r+5),cx+v.x*(r+9),cy+v.y*(r+9),t%5==0?1.6f:.8f);
        }
        juce::Path track,fill;track.addCentredArc(cx,cy,r+2,r+2,0,start,end,true);
        fill.addCentredArc(cx,cy,r+2,r+2,0,start,start+(end-start)*pos,true);
        g.setColour(juce::Colour(0xff434b51));g.strokePath(track,juce::PathStrokeType(2.2f));
        g.setColour(juce::Colour(0xffd8a66b));g.strokePath(fill,juce::PathStrokeType(2.2f));
        g.setColour(juce::Colour(0xff14191c));g.fillEllipse(cx-r-1,cy-r+2,2*r+2,2*r+2);
        g.setGradientFill(juce::ColourGradient(juce::Colour(0xff646d74),cx,cy-r,juce::Colour(0xff282e33),cx,cy+r,false));
        g.fillEllipse(cx-r,cy-r,2*r,2*r);
        g.setColour(juce::Colour(0xff91999d));g.drawEllipse(cx-r,cy-r,2*r,2*r,1);
        g.setColour(juce::Colour(0xff30373d));g.fillEllipse(cx-r*.77f,cy-r*.77f,1.54f*r,1.54f*r);
        float angle=start+(end-start)*pos;
        auto v=juce::Point<float>(std::sin(angle),-std::cos(angle));
        g.setColour(juce::Colour(0xfff0ca90));g.drawLine(cx+v.x*r*.48f,cy+v.y*r*.48f,cx+v.x*r*.87f,cy+v.y*r*.87f,3.f);
    }
};
class LabEditor final : public juce::AudioProcessorEditor, private juce::Timer {
    LabProcessor& p;PanelLook look;
    using VA=juce::AudioProcessorValueTreeState;
    std::array<juce::Slider,5> knobs;
    juce::ToggleButton noise{"Circuit noise"},mix{"Mix amp"},bypass{"Bypass"};
    std::array<std::unique_ptr<VA::SliderAttachment>,5> attachments;
    std::unique_ptr<VA::ButtonAttachment> nA,miA,bA;
    float gr=0;
    void timerCallback() override {
        float target=p.gainReduction();
        gr+=(target-gr)*(target>gr?.62f:.23f);
        repaint(480,13,280,102);
    }
    void meter(juce::Graphics& g){
        auto b=juce::Rectangle<float>(480,12,280,103);
        g.setColour(juce::Colour(0xff11181c));g.fillRoundedRectangle(b,8);
        g.setColour(juce::Colour(0xffb7a78b));g.fillRoundedRectangle(b.reduced(5),5);
        auto face=b.reduced(8);g.setColour(juce::Colour(0xffe9dbc0));g.fillRoundedRectangle(face,4);
        float cx=face.getCentreX(),cy=face.getBottom()+49.f,r=115.f;
        // Wide, shallow moving-coil reduction scale, increasing clockwise.
        float start=-.95f,end=.95f;
        g.setColour(juce::Colour(0xff554b3e));
        juce::Path arc;arc.addCentredArc(cx,cy,r,r,0,start,end,true);g.strokePath(arc,juce::PathStrokeType(1.3f));
        for(int v=0;v<=20;v++){
            float a=start+(end-start)*v/20.f;
            auto dir=juce::Point<float>(std::sin(a),-std::cos(a));
            g.setColour(v>=15?juce::Colour(0xff985235):juce::Colour(0xff51493d));
            g.drawLine(cx+dir.x*r,cy+dir.y*r,cx+dir.x*(r-(v%5==0?10:5)),cy+dir.y*(r-(v%5==0?10:5)),v%5==0?1.4f:.8f);
            if(v%5==0){g.setFont(10.f);g.drawText(juce::String(v),int(cx+dir.x*(r+12)-12),int(cy+dir.y*(r+12)-8),24,15,juce::Justification::centred);}
        }
        float a=start+(end-start)*juce::jlimit(0.f,1.f,gr/20.f);
        auto dir=juce::Point<float>(std::sin(a),-std::cos(a));
        g.saveState();g.reduceClipRegion(face.toNearestInt());
        g.setColour(juce::Colour(0xff984f37));g.drawLine(cx+dir.x*30,cy+dir.y*30,cx+dir.x*(r-2),cy+dir.y*(r-2),2.f);
        g.restoreState();
        g.setFont(juce::Font(12.f,juce::Font::bold));g.setColour(juce::Colour(0xff524b3f));
        g.drawText("GAIN REDUCTION",493,18,120,16,juce::Justification::centredLeft);
        g.drawText(juce::String(gr,1)+" dB",663,18,83,16,juce::Justification::centredRight);
    }
public:
    explicit LabEditor(LabProcessor& owner):AudioProcessorEditor(owner),p(owner){
        setLookAndFeel(&look);
        const char* ids[]={"threshold","ratio","attack","release","makeup"};
        const char* names[]={"Threshold","Ratio","Attack","Release","Makeup"};
        for(int i=0;i<5;++i){
            auto& k=knobs[i];k.setSliderStyle(juce::Slider::RotaryHorizontalVerticalDrag);
            k.setRotaryParameters(juce::MathConstants<float>::pi*1.25f,juce::MathConstants<float>::pi*2.75f,true);
            k.setTextBoxStyle(juce::Slider::TextBoxBelow,false,90,24);
            k.setName(names[i]);k.setTooltip(names[i]);addAndMakeVisible(k);
            attachments[i]=std::make_unique<VA::SliderAttachment>(p.parameters(),ids[i],k);
        }
        for(auto* b:{&noise,&mix,&bypass})addAndMakeVisible(*b);
        nA=std::make_unique<VA::ButtonAttachment>(p.parameters(),"noise",noise);
        miA=std::make_unique<VA::ButtonAttachment>(p.parameters(),"mix",mix);
        bA=std::make_unique<VA::ButtonAttachment>(p.parameters(),"bypass",bypass);
        setSize(780,305);startTimerHz(40);
    }
    ~LabEditor() override {stopTimer();setLookAndFeel(nullptr);}
    void resized() override{
        for(int i=0;i<5;++i)knobs[i].setBounds(22+i*150,142,136,116);
        noise.setBounds(23,269,139,26);mix.setBounds(172,269,120,26);bypass.setBounds(315,269,120,26);
    }
    void paint(juce::Graphics& g)override{
        g.fillAll(juce::Colour(0xff242d32));
        g.setGradientFill(juce::ColourGradient(juce::Colour(0xff3a4348),0,0,juce::Colour(0xff20282d),0,305,false));
        g.fillRoundedRectangle(5,5,770,295,8);
        g.setColour(juce::Colour(0xff12191c));g.drawRoundedRectangle(5,5,770,295,8,1.4f);
        g.setColour(juce::Colour(0xffdeaa6c));g.setFont(juce::Font(30.f,juce::Font::bold));
        g.drawText("E26 / E27",22,16,440,36,juce::Justification::centredLeft);
        g.setColour(juce::Colour(0xffede5d6));g.setFont(17.f);
        g.drawText(VCA_VARIANCE==3?"GOLD CAN  /  STEREO DYNAMICS":"STEREO DYNAMICS  /  LAB",24,53,440,22,juce::Justification::centredLeft);
        g.setColour(juce::Colour(0xffa9b3b4));g.setFont(12.f);
        g.drawText("Circuit Dynamics Lab  /  v0.12  /  "+juce::String(ENGINE_MODE==2?4:2)+"x",24,80,440,19,juce::Justification::centredLeft);
        meter(g);
        g.setColour(juce::Colour(0xff141c21));g.fillRoundedRectangle(15,119,750,144,6);
        g.setColour(juce::Colour(0xffaaa69a));g.setFont(juce::Font(12.f,juce::Font::bold));
        const char* names[]={"THRESHOLD","RATIO","ATTACK","RELEASE","MAKEUP"};
        for(int i=0;i<5;++i)g.drawText(names[i],22+i*150,124,136,18,juce::Justification::centred);
        g.setColour(juce::Colour(0xff9fa9aa));g.setFont(11.f);
        g.drawText("+18 dBu = 0 dBFS  |  "+juce::String(ENGINE_MODE==2?90:60)+" samples",460,271,298,22,juce::Justification::centredRight);
    }
};
juce::AudioProcessorEditor* LabProcessor::createEditor(){return new LabEditor(*this);}
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new LabProcessor();}
