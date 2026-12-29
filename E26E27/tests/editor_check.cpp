#include <juce_audio_utils/juce_audio_utils.h>
#include <iostream>
#include <cstdlib>
#include <vector>
#include <cmath>

juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter();
namespace {
juce::Component* find(juce::Component& root,const juce::String& id){
    if(root.getComponentID()==id)return &root;
    for(auto* child:root.getChildren())if(auto* hit=find(*child,id))return hit;
    return nullptr;
}
juce::RangedAudioParameter& parameter(juce::AudioProcessor& p,const juce::String& id){
    for(auto* param:p.getParameters()){
        if(auto* r=dynamic_cast<juce::RangedAudioParameter*>(param);r&&r->getParameterID()==id)return *r;
    }
    std::cerr<<"Missing parameter: "<<id<<'\n';std::abort();
}
double actual(juce::RangedAudioParameter& p){return p.convertFrom0to1(p.getValue());}
void set(juce::RangedAudioParameter& p,float value){p.setValueNotifyingHost(p.convertTo0to1(value));}
bool eq(double a,double b){return std::abs(a-b)<.001;}
void require(bool pass,const char* what){if(!pass){std::cerr<<what<<'\n';std::exit(1);}}
}
int main(){
    juce::ScopedJuceInitialiser_GUI initialiser;
    std::unique_ptr<juce::AudioProcessor> p(createPluginFilter());
    std::unique_ptr<juce::AudioProcessorEditor> editor(p->createEditor());
    require(editor!=nullptr,"Missing editor");
    require(p->getName()=="Bus Compressor","Incorrect product name");
    auto* settings=dynamic_cast<juce::Button*>(find(*editor,"settings"));
    auto* drawer=find(*editor,"settingsdrawer");
    require(settings&&drawer&&!drawer->isVisible(),"Settings should initially be collapsed");
    settings->setToggleState(true,juce::sendNotificationSync);
    require(drawer->isVisible(),"Settings did not open");
    auto* blendKnob=dynamic_cast<juce::Slider*>(find(*editor,"blend"));
    auto& blend=parameter(*p,"blend");
    require(blendKnob&&eq(actual(blend),100)&&eq(blendKnob->getValue(),100),"Blend must default fully wet");
    set(blend,37.5f);require(eq(blendKnob->getValue(),37.5),"Blend automation not reflected");
    blendKnob->setValue(52.5,juce::sendNotificationSync);require(eq(actual(blend),52.5),"Blend UI not connected");
    juce::MemoryBlock bState;p->getStateInformation(bState);set(blend,0);
    p->setStateInformation(bState.getData(),int(bState.getSize()));
    require(eq(actual(blend),52.5)&&eq(blendKnob->getValue(),52.5),"Blend preset recall failed");
    set(blend,100);
    auto& crushEnable=parameter(*p,"crushEnabled");auto& crushMode=parameter(*p,"crushMode");auto& crushBlend=parameter(*p,"crushBlend");
    auto* cb=dynamic_cast<juce::Button*>(find(*editor,"crushEnabled"));
    auto* cm=dynamic_cast<juce::ComboBox*>(find(*editor,"crushMode"));
    auto* cblend=dynamic_cast<juce::Slider*>(find(*editor,"crushBlend"));
    require(cb&&cm&&cblend,"Missing Crush settings");
    require(eq(actual(crushEnable),0)&&eq(actual(crushMode),1)&&eq(actual(crushBlend),100),"Crush defaults");
    require(!cm->isVisible()&&!cblend->isVisible(),"Disabled Crush controls visible");
    cb->setToggleState(true,juce::sendNotificationSync);
    require(eq(actual(crushEnable),1)&&cm->isVisible()&&cblend->isVisible(),"Crush controls did not appear");
    for(int k=0;k<3;++k){
        set(crushMode,float(k));require(cm->getSelectedId()==k+1,"Crush choice automation");
        cm->setSelectedId((k+1)%3+1,juce::sendNotificationSync);require(eq(actual(crushMode),(k+1)%3),"Crush choice UI");
    }
    set(crushBlend,45);require(eq(cblend->getValue(),45),"Crush Blend automation");
    cblend->setValue(37,juce::sendNotificationSync);require(eq(actual(crushBlend),37),"Crush Blend UI");
    set(crushMode,2);juce::MemoryBlock cState;p->getStateInformation(cState);
    set(crushEnable,0);set(crushMode,0);set(crushBlend,0);
    p->setStateInformation(cState.getData(),int(cState.getSize()));
    require(eq(actual(crushEnable),1)&&eq(actual(crushMode),2)&&eq(actual(crushBlend),37)&&cm->isVisible(),"Crush preset recall");
    set(crushEnable,0);require(!cm->isVisible()&&!cblend->isVisible(),"Crush controls not hidden");
    set(crushMode,1);set(crushBlend,100);
    auto& ratio=parameter(*p,"ratio");
    auto* knob=dynamic_cast<juce::Slider*>(find(*editor,"ratio"));
    require(knob!=nullptr,"Missing ratio control");
    constexpr std::array<int,4> expected{3,0,1,2};
    for(int i=0;i<4;++i){
        knob->setValue(i,juce::sendNotificationSync);
        require(eq(actual(ratio),expected[size_t(i)]),"Incorrect panel-to-host ratio map");
    }
    for(int i=0;i<4;++i){
        set(ratio,float(expected[size_t(i)]));
        require(eq(knob->getValue(),i),"Incorrect host-to-panel ratio map");
    }
    for(const auto* id:{"attack","release","threshold","makeup"}){
        auto* slider=dynamic_cast<juce::Slider*>(find(*editor,id));
        require(slider!=nullptr,"Missing physical rotary control");
        auto& param=parameter(*p,id);
        const auto range=param.getNormalisableRange();
        slider->setValue(range.start,juce::sendNotificationSync);
        require(eq(actual(param),range.start),"Rotary minimum not connected");
        slider->setValue(range.end,juce::sendNotificationSync);
        require(eq(actual(param),range.end),"Rotary maximum not connected");
        for(float v=range.start;v<=range.end+.01f&&range.interval>=1.f;v+=range.interval){
            set(param,v);require(eq(slider->getValue(),v),"Selector automation mismatch");
        }
        set(param,param.convertFrom0to1(param.getDefaultValue()));
    }
    auto* in=dynamic_cast<juce::Button*>(find(*editor,"in"));
    require(in!=nullptr,"Missing IN button");
    auto& bypass=parameter(*p,"bypass");
    set(bypass,1);require(!in->getToggleState(),"IN not inverse of bypass");
    set(bypass,0);require(in->getToggleState(),"IN not inverse of bypass");
    in->setToggleState(false,juce::sendNotificationSync);require(eq(actual(bypass),1),"IN cannot turn compressor off");
    in->setToggleState(true,juce::sendNotificationSync);require(eq(actual(bypass),0),"IN cannot turn compressor on");
    for(const auto* id:{"noise","gseries","xlogic"}){
        auto* toggle=dynamic_cast<juce::Button*>(find(*editor,id));
        require(toggle!=nullptr,"Missing utility control");
        auto& param=parameter(*p,id);
        set(param,1);require(toggle->getToggleState(),"Utility automation not reflected");
        set(param,0);require(!toggle->getToggleState(),"Utility automation not reflected");
        toggle->setToggleState(true,juce::sendNotificationSync);require(eq(actual(param),1),"Utility control not connected");
        set(param,param.convertFrom0to1(param.getDefaultValue()));
    }
    require(!find(*editor,"mix"),"Legacy Mix Amp control is visible");
    auto& hp=parameter(*p,"schpf");
    auto* hpBox=dynamic_cast<juce::ComboBox*>(find(*editor,"schpf"));
    require(hpBox&&eq(actual(hp),0),"Missing HPF or incorrect default");
    for(int k=0;k<4;++k){
        set(hp,float(k));require(hpBox->getSelectedId()==k+1,"HPF automation not reflected");
        hpBox->setSelectedId((k+1)%4+1,juce::sendNotificationSync);
        require(eq(actual(hp),(k+1)%4),"HPF selector not connected");
    }
    set(hp,3);juce::MemoryBlock hState;p->getStateInformation(hState);
    set(hp,0);p->setStateInformation(hState.getData(),int(hState.getSize()));
    require(eq(actual(hp),3)&&hpBox->getSelectedId()==4,"HPF preset recall failed");
    set(hp,0);
    auto& gseries=parameter(*p,"gseries");
    auto& mix=parameter(*p,"mix");
    auto& xlogic=parameter(*p,"xlogic");
    auto* gb=dynamic_cast<juce::Button*>(find(*editor,"gseries"));
    auto* xb=dynamic_cast<juce::Button*>(find(*editor,"xlogic"));
    require(gb&&gb->getButtonText()=="G-Series","G-Series capitalization");
    require(eq(actual(xlogic),0),"Default X-Logic must be off");
    set(gseries,1);set(xlogic,1);require(xb->getToggleState()&&!gb->getToggleState(),"Host conflict must prioritize X-Logic");
    gb->setToggleState(true,juce::sendNotificationSync);
    require(eq(actual(gseries),1)&&eq(actual(xlogic),0)&&gb->getToggleState(),"G selection must clear X-Logic");
    xb->setToggleState(true,juce::sendNotificationSync);
    require(eq(actual(xlogic),1)&&eq(actual(gseries),0)&&xb->getToggleState(),"X selection must clear G-series");
    juce::MemoryBlock xState;p->getStateInformation(xState);set(xlogic,0);
    p->setStateInformation(xState.getData(),int(xState.getSize()));
    require(eq(actual(xlogic),1)&&xb->getToggleState(),"X-Logic preset recall failed");
    set(xlogic,0);
    require(eq(actual(gseries),0),"Default G-series mode must be off");
    set(gseries,1);set(ratio,3);juce::MemoryBlock state;p->getStateInformation(state);
    set(ratio,0);set(gseries,0);p->setStateInformation(state.getData(),int(state.getSize()));
    require(eq(actual(ratio),3)&&eq(knob->getValue(),0),"Saved 1.5:1 state not recalled");
    require(eq(actual(gseries),1)&&dynamic_cast<juce::Button*>(find(*editor,"gseries"))->getToggleState(),"G-series not recalled");
    auto legacy=juce::AudioProcessor::getXmlFromBinary(state.getData(),int(state.getSize()));
    for(const auto* id:{"gseries","xlogic","schpf","blend","crushEnabled","crushMode","crushBlend"})for(auto* child:legacy->getChildIterator()){
        if(child->getStringAttribute("id")==id){legacy->removeChildElement(child,true);break;}
    }
    for(auto* child:legacy->getChildIterator())if(child->getStringAttribute("id")=="mix")child->setAttribute("value",1.);
    juce::MemoryBlock old;juce::AudioProcessor::copyXmlToBinary(*legacy,old);
    set(hp,3);set(blend,12.5f);set(crushEnable,1);set(crushMode,0);set(crushBlend,15);p->setStateInformation(old.getData(),int(old.getSize()));
    require(eq(actual(blend),100),"Old preset must default to 100% wet");
    require(eq(actual(crushEnable),0)&&eq(actual(crushMode),1)&&eq(actual(crushBlend),100),"Legacy preset Crush defaults");
    require(eq(actual(gseries),0)&&eq(actual(xlogic),0)&&eq(actual(mix),0)&&eq(actual(hp),0),"Old preset must restore E and force mix off");
    set(ratio,1);set(parameter(*p,"noise"),0);
    auto render=[&](float mode,float legacyMix,int hpf=0){
        set(gseries,mode==1?1.f:0.f);set(xlogic,mode==2?1.f:0.f);set(mix,legacyMix);set(hp,float(hpf));p->prepareToPlay(44100,512);
        require(p->getLatencySamples()==90,"Latency changed");
        std::vector<float> result;juce::MidiBuffer midi;
        for(int b=0;b<8;++b){
            juce::AudioBuffer<float> buffer(2,512);
            for(int i=0;i<512;++i){float sample=.35f*float(std::sin(2.*3.141592653589793*80.*(b*512+i)/44100.));buffer.setSample(0,i,sample);buffer.setSample(1,i,sample);}
            p->processBlock(buffer,midi);auto* ptr=buffer.getReadPointer(0);result.insert(result.end(),ptr,ptr+512);
        }
        return result;
    };
    auto e=render(0,0);require(e==render(0,1),"Legacy Mix Amp affected E DSP");
    auto g=render(1,0);require(g==render(1,1),"Legacy Mix Amp affected G DSP");
    require(e!=g,"G switch has no DSP effect");
    auto x=render(2,0);require(x==render(2,1),"Legacy Mix Amp affected X DSP");
    require(x!=e&&x!=g,"X switch has no independent effect");
    for(int mode=0;mode<3;++mode){auto h0=render(float(mode),0,0);for(int k=1;k<4;++k)require(h0!=render(float(mode),0,k),"HPF did not affect detector DSP");}
    set(hp,0);
    set(crushEnable,1);set(crushMode,1);set(crushBlend,0);
    require(render(0,0)==e,"Zero Crush Blend is not transparent");
    set(crushBlend,100);auto crushTwo=render(0,0);
    require(crushTwo!=e,"Crush did not change DSP");
    for(int m:{0,2}){set(crushMode,float(m));require(crushTwo!=render(0,0),"Crush voice not independently connected");}
    set(crushMode,1);
    set(gseries,0);set(xlogic,0);set(mix,0);set(parameter(*p,"noise"),1);
    // Real editor snapshots with settings open and closed.
    auto expanded=editor->createComponentSnapshot(editor->getLocalBounds(),true,1.f);
    auto expandedFile=juce::File::getCurrentWorkingDirectory().getChildFile("editor-settings-preview.png");
    expandedFile.deleteFile();auto expandedOut=expandedFile.createOutputStream();
    juce::PNGImageFormat expandedFormat;
    require(expandedOut&&expandedFormat.writeImageToStream(expanded,*expandedOut),"Could not render settings preview");
    expandedOut->flush();expandedOut.reset();set(crushEnable,0);
    settings->setToggleState(false,juce::sendNotificationSync);
    require(!drawer->isVisible(),"Settings did not close");
    require(eq(actual(blend),100),"Closing menu changed blend");
    // A real rendered JUCE editor, rather than a mock-up. No display or audio device required.
    auto preview=editor->createComponentSnapshot(editor->getLocalBounds(),true,1.0f);
    require(preview.isValid(),"Could not render editor");
    auto f=juce::File::getCurrentWorkingDirectory().getChildFile("editor-preview.png");
    f.deleteFile();auto out=f.createOutputStream();require(out!=nullptr,"Could not open preview file");
    juce::PNGImageFormat format;require(format.writeImageToStream(preview,*out),"Could not encode preview");
    out->flush();
    editor->setSize(588,914);require(editor->getWidth()==588&&editor->getHeight()==914,"Unable to resize");
    auto resized=editor->createComponentSnapshot(editor->getLocalBounds(),true,1.f);
    require(resized.isValid(),"Scaled preview not renderable");
    std::cout<<"PASS: ratio mapping, all rotary controls, IN inversion, utility options, sidechain HPF, settings drawer, main blend, Crush controls and DSP, state recall, editor rendering and resizing.\n";
}
