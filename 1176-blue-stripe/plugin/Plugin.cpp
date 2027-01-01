// Experimental physical-circuit VST3 adapter. The JUCE target has not been
// built or host-validated in this environment. No synthetic compression law.
#include <juce_audio_utils/juce_audio_utils.h>
#include <juce_gui_basics/juce_gui_basics.h>
#include <BinaryData.h>
#ifdef REVA_BOUNDED_MODEL
#include "../bounded_reva/reduced_core.hpp"
#else
#include "native_mna.hpp"
#endif
#include "oversampling.hpp"
#include <atomic>
#include <memory>
using Core=native1176::Solver;
using OS=native1176::Oversampler<Core>;
class Processor final : public juce::AudioProcessor {
public:
 juce::AudioProcessorValueTreeState apvts;
 std::unique_ptr<Core> core;std::unique_ptr<OS> dsp;
 std::atomic<float> meterDb{0},vuDb{-20};
 double meterSmooth=0;bool lastNoise=true;std::atomic<int> unresolved{0};
 float last[7]={-1,-1,-1,-1,-1,-1,-1};int activeOS=2;
 // -18dBFS = +4dBu at the nominal matched 600-ohm input.
 static constexpr double fsVolts=.775*1.4142135623730951*12.589254117941675;
 static juce::AudioProcessorValueTreeState::ParameterLayout layout(){
   using F=juce::AudioParameterFloat;using C=juce::AudioParameterChoice;using B=juce::AudioParameterBool;
   juce::AudioProcessorValueTreeState::ParameterLayout l;
   l.add(std::make_unique<F>(juce::ParameterID{"input",1},"Input",juce::NormalisableRange<float>(0,1),float(native1176::initialInput)));
   l.add(std::make_unique<F>(juce::ParameterID{"output",1},"Output",juce::NormalisableRange<float>(0,1),float(native1176::initialOutput)));
   l.add(std::make_unique<F>(juce::ParameterID{"attack",1},"Attack",juce::NormalisableRange<float>(0,1),1.f));
   l.add(std::make_unique<F>(juce::ParameterID{"release",1},"Release",juce::NormalisableRange<float>(0,1),1.f));
   l.add(std::make_unique<C>(juce::ParameterID{"ratio",1},"Ratio",juce::StringArray{"20","12","8","4","All"},3));
   l.add(std::make_unique<C>(juce::ParameterID{"meter",1},"Meter",juce::StringArray{"GR","+8","+4","Off"},0));
   l.add(std::make_unique<B>(juce::ParameterID{"gr",1},"Gain reduction",true));
   l.add(std::make_unique<C>(juce::ParameterID{"os",1},"Oversampling (next prepare)",juce::StringArray{"2x","4x"},0));
   l.add(std::make_unique<B>(juce::ParameterID{"noise",1},"Circuit noise",true));
   return l;
 }
 Processor():juce::AudioProcessor(BusesProperties().withInput("Input",juce::AudioChannelSet::mono(),true).withOutput("Output",juce::AudioChannelSet::mono(),true)),apvts(*this,nullptr,"Parameters",layout()){}
 float val(const char* s)const{return apvts.getRawParameterValue(s)->load();}
 const juce::String getName()const override{return "1176 Blue Stripe";}
 bool acceptsMidi()const override{return false;}bool producesMidi()const override{return false;}bool isMidiEffect()const override{return false;}
 double getTailLengthSeconds()const override{return 2.5;}
 int getNumPrograms()override{return 1;}int getCurrentProgram()override{return 0;}void setCurrentProgram(int)override{}const juce::String getProgramName(int)override{return {}; }void changeProgramName(int,const juce::String&)override{}
 bool isBusesLayoutSupported(const BusesLayout& b)const override{return b.getMainInputChannelSet()==juce::AudioChannelSet::mono()&&b.getMainOutputChannelSet()==juce::AudioChannelSet::mono();}
 void prepareToPlay(double rate,int)override{
   activeOS=val("os")>.5f?4:2;core=std::make_unique<Core>(rate*activeOS);dsp=std::make_unique<OS>(*core,activeOS);
   const int r[]={20,12,8,4,4};int index=juce::jlimit(0,4,int(val("ratio")));
   if(!core->prepareSwitchPlans(val("input"),val("output"),val("attack"),1.-val("release"),r[index],val("gr")>.5,index==4))unresolved.fetch_add(1);
   #if defined(REVA_HAIRBALL_V114) || defined(REVA_BOUNDED_MODEL)
   lastNoise=val("noise")>.5f;
#if defined(REVA_HAIRBALL_V114)
   static std::atomic<uint32_t> nextSeed{0x6f4a7c15u};
   core->seedNoise(nextSeed.fetch_add(0x9e3779b9u,std::memory_order_relaxed));
#endif
   core->enableNoise(lastNoise);
#endif
   meterSmooth=0;
#if defined(REVA_HAIRBALL_V114)
   meterSmooth=core->meterVolts();
#endif
   setLatencySamples(OS::latency(activeOS));std::fill(std::begin(last),std::end(last),-1.f);
 }
 void releaseResources()override{dsp.reset();core.reset();}
 void processBlock(juce::AudioBuffer<float>& audio,juce::MidiBuffer&)override{
   juce::ScopedNoDenormals noDenormals;if(!core||!dsp){audio.clear();return;}
   const float values[]={val("input"),val("output"),val("attack"),val("release"),val("ratio"),val("gr"),val("meter")};
   bool change=false;for(int i=0;i<6;++i)if(last[i]!=values[i])change=true;
   if(change){const int r[]={20,12,8,4,4};int index=juce::jlimit(0,4,int(values[4]));
     core->setControls(values[0],values[1],values[2],1.-values[3],r[index],values[5]>.5,index==4);
     std::copy(values,values+7,last);
   }
   auto* x=audio.getWritePointer(0);double energy=0;
#if defined(REVA_HAIRBALL_V114) || defined(REVA_BOUNDED_MODEL)
   bool noise=val("noise")>.5f;if(noise!=lastNoise){core->enableNoise(noise);lastNoise=noise;}
   const double coeff=1.-std::exp(-1./(.065*getSampleRate()));
#endif
   for(int i=0;i<audio.getNumSamples();++i){
      // The real input source has Thevenin amplitude twice matched terminal volts.
      double y=dsp->process(2*fsVolts*x[i]);energy+=y*y;x[i]=float(y/fsVolts);
#if defined(REVA_HAIRBALL_V114) || defined(REVA_BOUNDED_MODEL)
      // Actual bridge current, with a mechanical VU response; tracking is
      // a nominal trim and is not claimed as hardware-calibrated.
      meterSmooth+=coeff*(core->meterVolts()-meterSmooth);
#endif
   }
   unresolved.store(core->fails());
   double rms=std::sqrt(energy/std::max(1,audio.getNumSamples()));
   vuDb.store(float(20*std::log10(std::max(rms/.775,1e-12))));
   // Development meter proxy from the physical gain-cell divider. The actual
   // historical GR-meter bridge and ballistics are not yet ported/validated.
#if defined(REVA_HAIRBALL_V114) || defined(REVA_BOUNDED_MODEL)
   meterDb.store(float(20*std::log10(std::max(1.e-6,meterSmooth/(3900.*9.927236447904545e-5)))));
#else
   auto q=reva::channel(.001,core->cv(),0,reva::onsemi_region);
   double g=std::max(0.,q.d_drain);meterDb.store(float(-20*std::log10(1+27000*g)));
#endif
 }
 void getStateInformation(juce::MemoryBlock& b)override{auto xml=apvts.copyState().createXml();copyXmlToBinary(*xml,b);}
 void setStateInformation(const void* d,int n)override{if(auto xml=getXmlFromBinary(d,n))if(xml->hasTagName(apvts.state.getType()))apvts.replaceState(juce::ValueTree::fromXml(*xml));}
 bool hasEditor()const override{return true;}juce::AudioProcessorEditor* createEditor()override;
};
class KnobLook final : public juce::LookAndFeel_V4{
 juce::Image large=juce::ImageFileFormat::loadFrom(BinaryData::knob_large_png,BinaryData::knob_large_pngSize);
 juce::Image small=juce::ImageFileFormat::loadFrom(BinaryData::knob_small_png,BinaryData::knob_small_pngSize);
 void drawRotarySlider(juce::Graphics& g,int x,int y,int w,int h,float v,float,float,juce::Slider&)override{
   auto img=w>70?large:small;float a=juce::degreesToRadians(232.f+256.f*v); // pointer artwork faces up
   auto tx=juce::AffineTransform::scale(float(w)/img.getWidth(),float(h)/img.getHeight()).translated(float(x),float(y));
   tx=tx.rotated(a,x+w*.5f,y+h*.5f);g.drawImageTransformed(img,tx);
 }
};
class Rocker final : public juce::Button{
public:explicit Rocker(const juce::String& name):juce::Button(name){}
 void paintButton(juce::Graphics& g,bool over,bool down)override{
   auto b=getLocalBounds().toFloat().reduced(1);g.setColour(getToggleState()||down?juce::Colour(0xff303030):juce::Colour(0xff1d1d1d));g.fillRect(b);g.setColour(juce::Colour(0xff515151));g.drawLine(b.getX(),b.getY(),b.getRight(),b.getY(),1);g.setColour(juce::Colours::black);g.drawRect(b,1);
 }
};
class Editor final : public juce::AudioProcessorEditor,private juce::Timer{
 Processor& p;KnobLook look;
 juce::Image panel=juce::ImageFileFormat::loadFrom(BinaryData::faceplate_base_png,BinaryData::faceplate_base_pngSize);
 std::array<juce::Slider,4> knobs;
 std::array<std::unique_ptr<juce::AudioProcessorValueTreeState::SliderAttachment>,4> attachments;
 std::array<std::unique_ptr<Rocker>,8> buttons;
 void setParam(const char* id,float v){if(auto* param=p.apvts.getParameter(id)){param->beginChangeGesture();param->setValueNotifyingHost(v);param->endChangeGesture();}}
 void timerCallback()override{
   int ratio=int(p.val("ratio")),meter=int(p.val("meter"));
   for(int i=0;i<4;++i){buttons[i]->setToggleState(ratio==i||ratio==4,juce::dontSendNotification);buttons[4+i]->setToggleState(meter==i,juce::dontSendNotification);}
   repaint(806,52,196,99);
 }
public:
 explicit Editor(Processor& a):juce::AudioProcessorEditor(&a),p(a){
   const char* ids[]={"input","output","attack","release"};
   for(int i=0;i<4;++i){auto& k=knobs[i];k.setSliderStyle(juce::Slider::RotaryVerticalDrag);k.setTextBoxStyle(juce::Slider::NoTextBox,false,0,0);k.setLookAndFeel(&look);k.setTooltip(ids[i]);addAndMakeVisible(k);attachments[i]=std::make_unique<juce::AudioProcessorValueTreeState::SliderAttachment>(p.apvts,ids[i],k);}
   const char* labels[]={"20","12","8","4","GR","+8","+4","Off"};
   for(int i=0;i<8;++i){buttons[i]=std::make_unique<Rocker>(labels[i]);addAndMakeVisible(*buttons[i]);buttons[i]->onClick=[this,i](){if(i<4)setParam("ratio",juce::ModifierKeys::getCurrentModifiers().isShiftDown()?1.f:float(i)/4.f);else setParam("meter",float(i-4)/3.f);};}
   setSize(1140,210);startTimerHz(30);
 }
 ~Editor()override{for(auto& k:knobs)k.setLookAndFeel(nullptr);}
 void resized()override{
   knobs[0].setBounds(84,55,102,102);knobs[1].setBounds(334,55,102,102);knobs[2].setBounds(582,39,43,43);knobs[3].setBounds(582,130,43,43);
   for(int i=0;i<4;++i){buttons[i]->setBounds(735,43+34*i,22,31);buttons[4+i]->setBounds(1046,43+34*i,22,31);}
 }
 void paint(juce::Graphics& g)override{
   g.drawImage(panel,getLocalBounds().toFloat());
   int m=int(p.val("meter"));if(m!=3){
     float db=m==0?p.meterDb.load():p.vuDb.load()-(m==1?8.f:4.f);float angle=juce::degreesToRadians(221.f+98.f*juce::jlimit(0.f,1.f,(db+20.f)/23.f));g.setColour(juce::Colour(0xff554b36));g.drawLine(904,136,904+67*std::cos(angle),136+67*std::sin(angle),1.2f);
   }
 }
 void mouseDown(const juce::MouseEvent& e)override{
   if(!e.mods.isPopupMenu()){if(juce::Rectangle<int>(548,79,35,23).contains(e.getPosition()))setParam("gr",p.val("gr")>.5f?0.f:1.f);return;}juce::PopupMenu menu;menu.addItem(1,"2x oversampling (next prepare)",true,p.val("os")==0);menu.addItem(2,"4x oversampling (next prepare)",true,p.val("os")>0);menu.addSeparator();menu.addItem(3,"Gain reduction enabled",true,p.val("gr")>.5f);menu.addItem(4,"Circuit noise",true,p.val("noise")>.5f);
   menu.showMenuAsync(juce::PopupMenu::Options().withTargetComponent(this),[safe=juce::Component::SafePointer<Editor>(this)](int r){if(!safe)return;if(r==1||r==2)safe->setParam("os",float(r-1));if(r==3)safe->setParam("gr",safe->p.val("gr")>.5f?0.f:1.f);if(r==4)safe->setParam("noise",safe->p.val("noise")>.5f?0.f:1.f);});
 }
};
juce::AudioProcessorEditor* Processor::createEditor(){return new Editor(*this);}
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter(){return new Processor();}
