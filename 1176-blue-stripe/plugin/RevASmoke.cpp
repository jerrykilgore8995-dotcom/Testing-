#include <juce_audio_processors/juce_audio_processors.h>
#include <juce_gui_basics/juce_gui_basics.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <iostream>
#include <vector>
int main(int argc,char**argv){
 if(argc!=2)return 2;
 juce::ScopedJuceInitialiser_GUI gui;
 juce::AudioPluginFormatManager formats;
 auto format=std::make_unique<juce::VST3PluginFormat>();
 juce::OwnedArray<juce::PluginDescription> descriptions;
 format->findAllTypesForFile(descriptions,juce::String::fromUTF8(argv[1]));
 if(descriptions.size()!=1)return 3;
 formats.addFormat(format.release());juce::String err;
 auto p=formats.createPluginInstance(*descriptions[0],44100,512,err);
 if(!p){std::cerr<<err<<std::endl;return 4;}
 auto set=[&](const char* name,float value){for(auto* x:p->getParameters())if(x->getName(100)==name){x->setValueNotifyingHost(value);return true;}return false;};
 if(!set("Input",.889386f)||!set("Output",.0779574f)||!set("Attack",1)||!set("Release",1)||!set("Ratio",0)||!set("Circuit noise",1))return 5;
 juce::AudioProcessor::BusesLayout layout;layout.inputBuses.add(juce::AudioChannelSet::mono());layout.outputBuses.add(juce::AudioChannelSet::mono());
 if(!p->setBusesLayout(layout))return 6;
 p->setNonRealtime(false);p->prepareToPlay(44100,512);
 if(p->getLatencySamples()!=80)return 7;
 auto editor=std::unique_ptr<juce::AudioProcessorEditor>(p->createEditorIfNeeded());if(!editor)return 8;
 auto image=editor->createComponentSnapshot(editor->getLocalBounds(),true,2.f);
 juce::FileOutputStream screenshot(juce::File::getCurrentWorkingDirectory().getChildFile("1176-RevA-editor.png"));
 if(!screenshot.openedOk()||!juce::PNGImageFormat().writeImageToStream(image,screenshot))return 9;
 editor.reset();
 constexpr double pi=3.141592653589793;constexpr int fs=44100,n=512,blocks=80;
 juce::AudioBuffer<float> audio(1,n);juce::MidiBuffer midi;
 for(int ratio=0;ratio<5;++ratio){
   if(!set("Ratio",float(ratio)/4))return 10;
   std::vector<double> elapsed;double energy=0;
   for(int b=0;b<blocks;++b){
     for(int i=0;i<n;++i){
       double t=double(b*n+i)/fs;
       double env=b<32?.026:b<48?.065:b<64?.009:0.;
       audio.setSample(0,i,float(env*(.53*std::sin(2*pi*77*t)+.24*std::sin(2*pi*593*t)+.15*std::sin(2*pi*3241*t)+.08*std::sin(2*pi*12949*t))));
     }
     auto st=std::chrono::steady_clock::now();p->processBlock(audio,midi);
     if(b>=8)elapsed.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-st).count());
     for(int i=0;i<n;++i){double y=audio.getSample(0,i);if(!std::isfinite(y))return 11;energy+=y*y;}
   }
   std::sort(elapsed.begin(),elapsed.end());double avg=0;for(double x:elapsed)avg+=x;avg/=elapsed.size();
   double deadline=1000.*n/fs;int over=0;for(double x:elapsed)over+=x>deadline;
   std::cout<<"{\"ratio_index\":"<<ratio<<",\"os\":2,\"latency_samples\":"<<p->getLatencySamples()<<",\"mean_ms\":"<<avg<<",\"p95_ms\":"<<elapsed[(95*elapsed.size()+99)/100-1]<<",\"max_ms\":"<<elapsed.back()<<",\"over_deadline\":"<<over<<",\"output_energy\":"<<energy<<"}"<<std::endl;
   if(energy<1e-8)return 12;
 }
 juce::MemoryBlock state;p->getStateInformation(state);if(state.getSize()==0)return 13;p->setStateInformation(state.getData(),(int)state.getSize());
 p->releaseResources();return 0;
}
