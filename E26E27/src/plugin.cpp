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
#if VCA_VARIANCE==3
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"gseries",2},"G-Series",false));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"xlogic",3},"X-Logic",false));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"schpf",4},"Sidechain HPF",juce::StringArray{"Off","60 Hz","100 Hz","150 Hz"},0));
        layout.add(std::make_unique<juce::AudioParameterFloat>(juce::ParameterID{"blend",5},"Blend (%)",juce::NormalisableRange<float>{0.f,100.f,.1f},100.f));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"crushEnabled",6},"Crush",false));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"crushMode",7},"Crush Mode",juce::StringArray{"Crush 1","Crush 2","Crush 3"},1));
        layout.add(std::make_unique<juce::AudioParameterFloat>(juce::ParameterID{"crushBlend",8},"Crush Blend (%)",juce::NormalisableRange<float>{0.f,100.f,.1f},100.f));
#endif
        return layout;
    }
    float get(const char* id) const{return state.getRawParameterValue(id)->load();}
e26e27::Parameters readParameters() const{e26e27::Parameters p;p.threshold=get("threshold");p.makeup=get("makeup");p.ratio=int(get("ratio"));p.attack=int(get("attack"));p.release=int(get("release"));p.bypass=get("bypass")>0.5f;p.noise=get("noise")>0.5f;// Legacy mix ID is retained for session compatibility, but does not feed DSP in the primary build.
#if VCA_VARIANCE==3
        p.mix=false;p.blend=get("blend")*.01;p.crushMode=get("crushEnabled")>.5f?1+int(get("crushMode")):0;p.crushBlend=get("crushBlend")*.01;p.sidechainHPF=int(get("schpf"));p.vcaSpecimen=get("xlogic")>0.5f?4:get("gseries")>0.5f?2:3;
#else
        p.mix=get("mix")>0.5f;
#endif
        return p;}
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
    void setStateInformation(const void* bytes,int size)override{auto xml=getXmlFromBinary(bytes,size);if(xml&&xml->hasTagName(state.state.getType())){
        auto restored=juce::ValueTree::fromXml(*xml);
#if VCA_VARIANCE==3
        bool hasG=false,hasX=false,hasHP=false,hasBlend=false,hasCrush=false,hasCrushMode=false,hasCrushBlend=false;
        for(auto child:restored){
            if(child.getProperty("id").toString()=="gseries")hasG=true;
            if(child.getProperty("id").toString()=="xlogic")hasX=true;
            if(child.getProperty("id").toString()=="schpf")hasHP=true;
            if(child.getProperty("id").toString()=="blend")hasBlend=true;
            if(child.getProperty("id").toString()=="crushEnabled")hasCrush=true;
            if(child.getProperty("id").toString()=="crushMode")hasCrushMode=true;
            if(child.getProperty("id").toString()=="crushBlend")hasCrushBlend=true;
            if(child.getProperty("id").toString()=="mix")child.setProperty("value",0.f,nullptr);
        }
        auto addDefault=[&](const char* id,float value=0.f){juce::ValueTree mode("PARAM");mode.setProperty("id",id,nullptr);mode.setProperty("value",value,nullptr);restored.appendChild(mode,nullptr);};
        if(!hasG)addDefault("gseries");
        if(!hasX)addDefault("xlogic");
        if(!hasHP)addDefault("schpf");
        if(!hasBlend)addDefault("blend",100.f);
        if(!hasCrush)addDefault("crushEnabled");
        if(!hasCrushMode)addDefault("crushMode",1.f);
        if(!hasCrushBlend)addDefault("crushBlend",100.f);
#endif
        state.replaceState(restored);
    }}
};
#include "console_editor.hpp"
juce::AudioProcessorEditor* LabProcessor::createEditor(){return new LabEditor(*this);}
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new LabProcessor();}
