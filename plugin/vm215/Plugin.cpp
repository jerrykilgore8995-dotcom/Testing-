#include "Circuit.h"
#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_dsp/juce_dsp.h>
#include <atomic>
#include <memory>
using namespace juce;
using State=AudioProcessorValueTreeState;
namespace {
State::ParameterLayout parameters(){
 State::ParameterLayout p;
 p.add(std::make_unique<AudioParameterFloat>(ParameterID{"threshold",1},"Threshold (dBu)",NormalisableRange<float>{-20,20,.1f},0),
       std::make_unique<AudioParameterFloat>(ParameterID{"ratio",1},"Ratio",NormalisableRange<float>{2,100,.1f,.35f},4),
       std::make_unique<AudioParameterFloat>(ParameterID{"makeup",1},"Output (dB)",NormalisableRange<float>{-24,16,.1f},0),
       std::make_unique<AudioParameterChoice>(ParameterID{"attack",1},"Attack",StringArray{"Fast","Slow"},0),
       std::make_unique<AudioParameterChoice>(ParameterID{"release",1},"Release",StringArray{"Fast","Auto"},0),
       std::make_unique<AudioParameterChoice>(ParameterID{"link",1},"Channels",StringArray{"Stereo link","Dual mono"},0),
       std::make_unique<AudioParameterBool>(ParameterID{"bypass",1},"Bypass",false));
 return p;
}
class Processor final: public AudioProcessor {
public:
 Processor():AudioProcessor(BusesProperties().withInput("Input",AudioChannelSet::stereo(),true).withOutput("Output",AudioChannelSet::stereo(),true)),state(*this,nullptr,"VM215",parameters()){
  th=state.getRawParameterValue("threshold");ra=state.getRawParameterValue("ratio");ma=state.getRawParameterValue("makeup");at=state.getRawParameterValue("attack");re=state.getRawParameterValue("release");li=state.getRawParameterValue("link");by=state.getRawParameterValue("bypass");bypass=state.getParameter("bypass");
 }
 const String getName()const override{return "VM215 Nodal";}
 bool acceptsMidi()const override{return false;}bool producesMidi()const override{return false;}bool isMidiEffect()const override{return false;}
 double getTailLengthSeconds()const override{return 3;}
 int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{} const String getProgramName(int)override{return {};}void changeProgramName(int,const String&)override{}
 bool isBusesLayoutSupported(const BusesLayout& b)const override {auto c=b.getMainInputChannelSet();return c==b.getMainOutputChannelSet()&&(c==AudioChannelSet::mono()||c==AudioChannelSet::stereo());}
 AudioProcessorParameter* getBypassParameter()const override{return bypass;}
 void prepareToPlay(double rate,int block)override{
  channels=std::max(1,getTotalNumInputChannels()); maxBlock=std::max(1,block);
  os=std::make_unique<dsp::Oversampling<float>>(size_t(channels),1,dsp::Oversampling<float>::filterHalfBandPolyphaseIIR,true,true);
  os->initProcessing(size_t(maxBlock));os->reset();
  setLatencySamples(int(std::round(os->getLatencyInSamples())));
  engine.prepare(rate*2.);
 }
 void releaseResources()override{}
 using AudioProcessor::processBlock;using AudioProcessor::processBlockBypassed;
 void processBlock(AudioBuffer<float>& b,MidiBuffer&)override{render(b,false);}
 void processBlockBypassed(AudioBuffer<float>& b,MidiBuffer&)override{render(b,true);}
 bool hasEditor()const override{return true;}
 AudioProcessorEditor* createEditor()override;
 void getStateInformation(MemoryBlock& b)override{if(auto x=state.copyState().createXml())copyXmlToBinary(*x,b);}
 void setStateInformation(const void* d,int n)override{if(auto x=getXmlFromBinary(d,n);x&&x->hasTagName(state.state.getType()))state.replaceState(ValueTree::fromXml(*x));}
 State state;std::atomic<float> left{0},right{0};
private:
 void render(AudioBuffer<float>& buffer,bool forced){
  ScopedNoDenormals dn;if(!os||buffer.getNumSamples()==0)return;
  vm::Settings s; s.threshold=th->load();s.ratio=ra->load();s.makeup=ma->load();s.fastAttack=at->load()<.5f;s.autoRelease=re->load()>.5f;s.linked=li->load()<.5f;s.bypass=forced||by->load()>.5f;
  dsp::AudioBlock<float> full(buffer);
  for(int offset=0;offset<buffer.getNumSamples();offset+=maxBlock){
   auto block=full.getSubBlock(size_t(offset),size_t(std::min(maxBlock,buffer.getNumSamples()-offset)));
   auto up=os->processSamplesUp(block);
   auto* l=up.getChannelPointer(0);auto* r=channels>1?up.getChannelPointer(1):nullptr;
   for(size_t i=0;i<up.getNumSamples();++i){double a=l[i],b=r?r[i]:0;engine.tick(a,b,s,channels);l[i]=float(a);if(r)r[i]=float(b);}
   os->processSamplesDown(block);
  }
  left.store(float(engine.meter(0)));right.store(float(engine.meter(channels>1?1:0)));
 }
 vm::Stereo engine;std::unique_ptr<dsp::Oversampling<float>> os;int channels=2,maxBlock=512;
 std::atomic<float>*th{},*ra{},*ma{},*at{},*re{},*li{},*by{};RangedAudioParameter* bypass{};
};
class Editor final:public AudioProcessorEditor,private Timer{
public:
 Editor(Processor& p):AudioProcessorEditor(p),proc(p){
  const char* ids[]={"threshold","ratio","makeup"};const char* labels[]={"THRESHOLD","RATIO","OUTPUT"};
  for(int i=0;i<3;++i){auto& k=knob[i];k.setSliderStyle(Slider::RotaryHorizontalVerticalDrag);k.setTextBoxStyle(Slider::TextBoxBelow,false,85,24);k.setColour(Slider::rotarySliderFillColourId,Colour(0xffd6aa64));k.setColour(Slider::rotarySliderOutlineColourId,Colour(0xff414b50));k.setColour(Slider::thumbColourId,Colour(0xfff1dfbd));k.setColour(Slider::textBoxTextColourId,Colour(0xffeee8dc));k.setColour(Slider::textBoxOutlineColourId,Colours::transparentBlack);addAndMakeVisible(k);names[i].setText(labels[i],dontSendNotification);names[i].setJustificationType(Justification::centred);names[i].setColour(Label::textColourId,Colour(0xffc9d1d0));addAndMakeVisible(names[i]);ka[i]=std::make_unique<State::SliderAttachment>(p.state,ids[i],k);}
  const char* ci[]={"attack","release","link"};const char* cl[]={"ATTACK","RELEASE","LINK"};
  for(int i=0;i<3;++i){auto* param=dynamic_cast<AudioParameterChoice*>(p.state.getParameter(ci[i]));box[i].addItemList(param->choices,1);box[i].setColour(ComboBox::backgroundColourId,Colour(0xff30393b));box[i].setColour(ComboBox::textColourId,Colour(0xffeee8dc));addAndMakeVisible(box[i]);small[i].setText(cl[i],dontSendNotification);small[i].setJustificationType(Justification::centred);small[i].setColour(Label::textColourId,Colour(0xffc9d1d0));addAndMakeVisible(small[i]);ba[i]=std::make_unique<State::ComboBoxAttachment>(p.state,ci[i],box[i]);}
  bypass.setButtonText("BYPASS");bypass.setColour(ToggleButton::textColourId,Colour(0xffeee8dc));addAndMakeVisible(bypass);bp=std::make_unique<State::ButtonAttachment>(p.state,"bypass",bypass);
  setSize(640,315);startTimerHz(30);
 }
 void resized()override{for(int i=0;i<3;++i){names[i].setBounds(22+i*130,81,112,22);knob[i].setBounds(22+i*130,100,112,124);small[i].setBounds(22+i*130,235,112,20);box[i].setBounds(22+i*130,257,112,28);}bypass.setBounds(463,253,110,34);}
 void paint(Graphics& g)override{
  g.fillAll(Colour(0xff1b2327));g.setColour(Colour(0xffd6aa64));g.fillRect(0,0,getWidth(),3);g.setColour(Colour(0xffebe1cb));g.setFont(FontOptions(30,Font::bold));g.drawText("VM215",22,13,200,44,Justification::centredLeft);
  g.setFont(FontOptions(12));g.setColour(Colour(0xffa8b4b4));g.drawText("45V DIFFERENTIAL VARI-MU  /  NODAL SOLVER",24,53,500,19,Justification::centredLeft);g.setColour(Colour(0xff313d41));g.drawLine(20,76,float(getWidth()-20),76);
  g.setColour(Colour(0xff11181a));g.fillRoundedRectangle(427,94,191,136,7);g.setColour(Colour(0xffc9d1d0));g.setFont(FontOptions(13,Font::bold));g.drawText("GAIN REDUCTION",438,101,170,22,Justification::centred);
  float v[2]={proc.left.load(),proc.right.load()};for(int c=0;c<2;++c){int y=133+c*37;g.setColour(Colour(0xffbec7c6));g.drawText(c==0?"L":"R",438,y,15,18,Justification::centred);g.setColour(Colour(0xff344042));g.fillRoundedRectangle(458,float(y+2),145,14,2);g.setColour(Colour(0xffd6aa64));g.fillRoundedRectangle(458,float(y+2),145*std::clamp(v[c]/30.f,0.f,1.f),14,2);g.setColour(Colour(0xffd0d4d2));g.setFont(FontOptions(11));g.drawText(String(v[c],1)+" dB",458,y+17,145,16,Justification::centredRight);}
  g.setColour(Colour(0xff809093));g.setFont(FontOptions(11));g.drawText("12AT7  /  2N5401  /  2x",438,214,170,13,Justification::centred);
 }
private:
 void timerCallback()override{repaint(427,94,191,136);}
 Processor& proc;std::array<Slider,3> knob;std::array<Label,3> names,small;std::array<ComboBox,3> box;ToggleButton bypass;
 std::array<std::unique_ptr<State::SliderAttachment>,3> ka;std::array<std::unique_ptr<State::ComboBoxAttachment>,3> ba;std::unique_ptr<State::ButtonAttachment> bp;
};
AudioProcessorEditor* Processor::createEditor(){return new Editor(*this);}
}
AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new Processor();}
