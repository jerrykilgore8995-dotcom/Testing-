#include <juce_audio_utils/juce_audio_utils.h>
#include "engine.hpp"
#include <atomic>

class LabProcessor final : public juce::AudioProcessor {
    e26e27::Engine<ENGINE_MODE> engine;
    juce::AudioProcessorValueTreeState state;
    static juce::AudioProcessorValueTreeState::ParameterLayout makeLayout(){
        juce::AudioProcessorValueTreeState::ParameterLayout layout;
        auto floatParam=[&](const char* id,const char* name,float min,float max,float def){
            layout.add(std::make_unique<juce::AudioParameterFloat>(juce::ParameterID{id,1},name,juce::NormalisableRange<float>{min,max,.1f},def));
        };
        floatParam("threshold","Threshold (dBFS peak)",-50,0,-10);
        floatParam("makeup","Makeup (dB)",0,15,0);
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"ratio",1},"Ratio",juce::StringArray{"2:1","4:1","10:1"},1));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"attack",1},"Attack",juce::StringArray{"0.1 ms","0.3 ms","1 ms","3 ms","10 ms","30 ms"},3));
        layout.add(std::make_unique<juce::AudioParameterChoice>(juce::ParameterID{"release",1},"Release",juce::StringArray{"0.1 s","0.3 s","0.6 s","1.2 s","Auto"},4));
        layout.add(std::make_unique<juce::AudioParameterBool>(juce::ParameterID{"bypass",1},"Bypass",false));
        return layout;
    }
    float get(const char* id) const{return state.getRawParameterValue(id)->load();}
public:
    LabProcessor():AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::stereo(),true).withOutput("Output",juce::AudioChannelSet::stereo(),true)),state(*this,nullptr,"PARAMETERS",makeLayout()){}
    const juce::String getName() const override{return JucePlugin_Name;}
    void prepareToPlay(double rate,int) override{engine.reset(rate);setLatencySamples(0);}
    void releaseResources() override{}
    bool isBusesLayoutSupported(const BusesLayout& b) const override{
        return b.getMainInputChannelSet()==b.getMainOutputChannelSet()&&(b.getMainOutputChannelSet()==juce::AudioChannelSet::mono()||b.getMainOutputChannelSet()==juce::AudioChannelSet::stereo());
    }
    void processBlock(juce::AudioBuffer<float>& buf,juce::MidiBuffer&) override{
        juce::ScopedNoDenormals noDenormals;
        e26e27::Parameters p;p.threshold=get("threshold");p.makeup=get("makeup");p.ratio=int(get("ratio"));p.attack=int(get("attack"));p.release=int(get("release"));p.bypass=get("bypass")>0.5f;
        if(buf.getNumChannels()<1)return;
        auto* l=buf.getWritePointer(0);auto* r=buf.getNumChannels()>1?buf.getWritePointer(1):nullptr;
        for(int i=0;i<buf.getNumSamples();++i){float a=l[i],b=r?r[i]:a;engine.process(a,b,p);l[i]=a;if(r)r[i]=b;}
    }
    bool acceptsMidi()const override{return false;} bool producesMidi()const override{return false;}
    bool isMidiEffect()const override{return false;} double getTailLengthSeconds()const override{return 0.;}
    int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{}
    const juce::String getProgramName(int)override{return {};}void changeProgramName(int,const juce::String&)override{}
    bool hasEditor()const override{return true;}
    juce::AudioProcessorEditor* createEditor()override{return new juce::GenericAudioProcessorEditor(*this);}
    void getStateInformation(juce::MemoryBlock& dest)override{auto xml=state.copyState().createXml();copyXmlToBinary(*xml,dest);}
    void setStateInformation(const void* bytes,int size)override{auto xml=getXmlFromBinary(bytes,size);if(xml&&xml->hasTagName(state.state.getType()))state.replaceState(juce::ValueTree::fromXml(*xml));}
};
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new LabProcessor();}
