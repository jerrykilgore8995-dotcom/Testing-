#pragma once
// Native hardware-style editor with a separate utility settings drawer.
#include <array>
#include <cmath>

namespace e26panel {
constexpr int width=392;
constexpr int height=609;
constexpr std::array<int,4> ratioPanelToEngine{3,0,1,2};
constexpr std::array<int,4> ratioEngineToPanel{1,2,3,0};
constexpr float pi=juce::MathConstants<float>::pi;
constexpr float radians(float deg){return deg*pi/180.0f;}
inline juce::Colour color(juce::uint32 rgb){return juce::Colour(rgb);}
inline juce::Point<float> radial(float x,float y,float r,float deg){
    return {x+r*std::sin(radians(deg)),y-r*std::cos(radians(deg))};
}
inline const juce::Colour ink=color(0xffdeddd3);
inline void print(juce::Graphics& g,const juce::String& s,float x,float y,float w,float h,float size,bool bold=false){
    g.setColour(ink);g.setFont(juce::Font(size,bold?juce::Font::bold:juce::Font::plain));
    g.drawText(s,juce::Rectangle<float>(x,y,w,h),juce::Justification::centred,false);
}

struct DialSpec { const char* id; const char* caption; float x,y,start,end; int count; };
// clockwise dial angles relative to vertical; selector stops have equal spacing, not log spacing.
constexpr std::array<DialSpec,5> dials{{
    {"threshold","THRESHOLD",111,237,-135,135,11},
    {"makeup","MAKE UP",281,237,-135,135,11},
    {"attack","ATTACK - mS",111,365,-100,100,6},
    {"release","RELEASE - S",281,365,-100,100,5},
    {"ratio","RATIO",111,493,-75,75,4}
}};

class ConsoleLook final : public juce::LookAndFeel_V4 {
public:
    ConsoleLook(){
        setColour(juce::ToggleButton::textColourId,ink);
        setColour(juce::ToggleButton::tickColourId,color(0xffe3d7bb));
        setColour(juce::ToggleButton::tickDisabledColourId,color(0xff595951));
        setColour(juce::ComboBox::backgroundColourId,color(0xff222420));
        setColour(juce::ComboBox::outlineColourId,color(0xff777970));
        setColour(juce::ComboBox::textColourId,ink);
        setColour(juce::ComboBox::arrowColourId,ink);
        setColour(juce::PopupMenu::backgroundColourId,color(0xff252723));
        setColour(juce::PopupMenu::textColourId,ink);
    }
    void drawRotarySlider(juce::Graphics& g,int x,int y,int w,int h,float pos,
                          float start,float end,juce::Slider& slider) override {
        const float cx=float(x)+float(w)*.5f,cy=float(y)+float(h)*.5f;
        const float r=juce::jmin(float(w),float(h))*.5f-6.f;
        // Separate pot bush, skirt, fluted side and molded pale top cap.
        g.setColour(color(0x80000000));g.fillEllipse(cx-r-3,cy-r+3,2*r+8,2*r+8);
        g.setColour(color(0xff171815));g.fillEllipse(cx-r-2,cy-r-2,2*r+4,2*r+4);
        g.setGradientFill(juce::ColourGradient(color(0xffaeb0a7),cx-r,cy-r,color(0xff53554e),cx+r,cy+r,false));
        g.fillEllipse(cx-r,cy-r,2*r,2*r);
        // The grip flutes rotate with the shaft.
        const float theta=start+(end-start)*pos;
        for(int j=0;j<32;++j){
            const float a=theta+2*pi*float(j)/32.f;
            const auto v=juce::Point<float>(std::sin(a),-std::cos(a));
            g.setColour(color(0xff51544e).withAlpha(.45f));
            g.drawLine(cx+v.x*(r-4),cy+v.y*(r-4),cx+v.x*(r-.4f),cy+v.y*(r-.4f),1.2f);
        }
        const float cap=r-4.5f;
        g.setGradientFill(juce::ColourGradient(color(0xffedeee5),cx-cap*.55f,cy-cap,color(0xffa8aba1),cx+cap,cy+cap,false));
        g.fillEllipse(cx-cap,cy-cap,2*cap,2*cap);
        g.setColour(color(0xffdedfd6));g.drawEllipse(cx-cap,cy-cap,2*cap,2*cap,.65f);
        g.setColour(color(0xff7f8177));g.drawEllipse(cx-r,cy-r,2*r,2*r,.8f);
        const auto direction=juce::Point<float>(std::sin(theta),-std::cos(theta));
        g.setColour(color(0xfff8f8ef).withAlpha(.62f));
        g.drawLine(cx+direction.x*3+.6f,cy+direction.y*3+.6f,cx+direction.x*(cap-2)+.6f,cy+direction.y*(cap-2)+.6f,3.2f);
        g.setColour(color(0xff383a34));
        g.drawLine(cx+direction.x*3,cy+direction.y*3,cx+direction.x*(cap-1.5f),cy+direction.y*(cap-1.5f),2.4f);
        if(slider.hasKeyboardFocus(false)){
            g.setColour(color(0xffe3d7bb).withAlpha(.65f));g.drawEllipse(cx-r-4,cy-r-4,2*r+8,2*r+8,1.f);
        }
    }
};

class InSwitch final : public juce::Button {
public:
    InSwitch():Button("IN") {setClickingTogglesState(true);setComponentID("in");setTitle("Compressor in");setTooltip("IN: engage compressor. Off: latency-compensated bypass.");}
private:
    void paintButton(juce::Graphics& g,bool hovered,bool down) override {
        const auto b=getLocalBounds().toFloat().reduced(3.f);
        g.setColour(color(0xaa000000));g.fillRect(b.translated(2,3));
        g.setColour(color(0xff131512));g.fillRect(b);
        g.setGradientFill(juce::ColourGradient(color(0xff6c6d65),b.getX(),b.getY(),color(0xff30322e),b.getRight(),b.getBottom(),false));
        g.fillRect(b.reduced(2));
        auto face=b.reduced(6).translated(0,down?1.f:0.f);
        const bool lit=getToggleState();
        g.setGradientFill(juce::ColourGradient(lit?color(0xfffff9e8):color(0xffbfc0b4),face.getCentreX(),face.getY(),lit?color(0xffddc9a1):color(0xff8e9188),face.getCentreX(),face.getBottom(),false));
        g.fillRect(face);g.setColour(lit?color(0xfffff8de):color(0xffe1e2d6));g.drawRect(face,1.f);
        if(lit){g.setColour(color(0xfffff8d6).withAlpha(.20f));g.fillRect(face.reduced(2));}
        g.setColour(color(0xff505047));g.setFont(juce::Font(12.f,juce::Font::bold));
        g.drawText("IN",face,juce::Justification::centred,false);
        if(hovered||hasKeyboardFocus(false)){g.setColour(ink.withAlpha(.7f));g.drawRect(b,1.f);}
    }
};

class ConsolePanel final : public juce::Component,private juce::Timer {
    LabProcessor& p;
    ConsoleLook look;
    using VA=juce::AudioProcessorValueTreeState;
    std::array<juce::Slider,5> knobs;
    InSwitch in;
    juce::ToggleButton noise{"NOISE"};
#if VCA_VARIANCE==3
    class SettingsDrawer final : public juce::Component {
    public:
        bool crushActive=false;
        SettingsDrawer(){setOpaque(true);setComponentID("settingsdrawer");}
        void paint(juce::Graphics& g) override{
            g.fillAll(color(0xff252723));
            g.setColour(color(0xff85877b));g.drawRect(getLocalBounds(),1);
            g.setColour(color(0xff4b4e46));g.drawHorizontalLine(45,12.f,float(getWidth()-12));
            print(g,"Sidechain HPF",12,55,132,25,12.f,true);
            print(g,"Blend",12,98,76,26,12.f,true);
            g.setColour(color(0xff4b4e46));g.drawHorizontalLine(137,12.f,float(getWidth()-12));
            if(crushActive)print(g,"Crush Blend",12,184,90,26,12.f,true);
        }
    };
    SettingsDrawer drawer;
    juce::TextButton settings{"Settings"};
    juce::Slider blendSlider;
    std::unique_ptr<VA::SliderAttachment> blendAttachment,crushBlendAttachment;
    juce::ToggleButton crushButton{"Crush"};
    juce::ComboBox crushMode;
    juce::Slider crushBlendSlider;
    std::unique_ptr<VA::ComboBoxAttachment> crushModeAttachment;
    std::unique_ptr<juce::ParameterAttachment> crushEnableAttachment;
    void showCrush(bool v){
        drawer.crushActive=v;crushMode.setVisible(v);crushBlendSlider.setVisible(v);
        drawer.setBounds(20,v?344:384,width-40,v?223:183);drawer.repaint();
    }
    juce::ToggleButton mix{"G-Series"},xlogic{"X-Logic"};
    juce::ComboBox schpf;
    std::unique_ptr<VA::ComboBoxAttachment> hpAttachment;
    std::unique_ptr<juce::ParameterAttachment> gAttachment,xAttachment;
    bool gRequested=false,xRequested=false;
    void syncModeButtons(){
        mix.setToggleState(gRequested&&!xRequested,juce::dontSendNotification);
        xlogic.setToggleState(xRequested,juce::dontSendNotification);
    }
#else
    juce::ToggleButton mix{"MIX AMP"};
#endif
    std::array<std::unique_ptr<VA::SliderAttachment>,4> attachments;
    std::unique_ptr<juce::ParameterAttachment> ratioAttachment,inAttachment;
    std::unique_ptr<VA::ButtonAttachment> nA,miA;
    juce::Image face;
    float gr=0.f;
    bool ratioDragging=false;

    void timerCallback() override {
        // Visual needle ballistics only. The atomically supplied GR is the existing engine meter.
        const float target=p.gainReduction();
        gr+=(target-gr)*(target>gr?.62f:.23f);
        repaint(39,23,314,160);
    }
    void drawScale(juce::Graphics& g,const DialSpec& d) {
        const juce::StringArray labels = juce::String(d.id)=="attack"?juce::StringArray{".1",".3","1","3","10","30"}
            :juce::String(d.id)=="release"?juce::StringArray{".1",".3",".6","1.2","AUTO"}
            :juce::String(d.id)=="ratio"?juce::StringArray{"1.5","2","4","10"}
            :juce::String(d.id)=="threshold"?juce::StringArray{"-15","0","+15"}:juce::StringArray{"0","7.5","15"};
        const bool continuous=d.count==11;
        for(int n=0;n<d.count;++n){
            const float a=d.start+(d.end-d.start)*float(n)/float(d.count-1);
            const auto dot=radial(d.x,d.y,39.5f,a);
            const bool major=!continuous||n%5==0;
            const float dotR=major?1.75f:1.25f;
            g.setColour(ink);g.fillEllipse(dot.x-dotR,dot.y-dotR,2*dotR,2*dotR);
            if(major){
                const auto label=radial(d.x,d.y,55.f,a);
                const int index=continuous?n/5:n;
                print(g,labels[index],label.x-22,label.y-8,44,16,11.5f,true);
            }
        }
        print(g,d.caption,d.x-76,d.y+(continuous?53.f:45.f),152,16,12.5f,true);
    }
    void prepareFace(){
        face=juce::Image(juce::Image::RGB,width,height,false);
        juce::Graphics g(face);
        g.setGradientFill(juce::ColourGradient(color(0xff3d3e3a),0,0,color(0xff31322f),width,height,false));
        g.fillAll();
        // Fine aged powdercoat grain; cached once, not recalculated per meter frame.
        juce::Random rng(0x26e27);
        for(int y=0;y<height;++y)for(int x=0;x<width;++x){
            const float amount=rng.nextFloat();
            g.setColour((amount>.5f?juce::Colours::white:juce::Colours::black).withAlpha(std::abs(amount-.5f)*.10f));
            g.fillRect(x,y,1,1);
        }
        g.setColour(color(0xff181a17));g.drawRect(0,0,width,height,1);
        g.setColour(color(0xff686b63));g.drawHorizontalLine(1,1,float(width-1));
        // Screen-printed outline around the actual stereo compressor section.
        g.setColour(ink.withAlpha(.88f));
        const float left=19.5f,right=width-19.5f,top=13.5f,bottom=555.f;
        g.drawLine(left,top,right,top,1.f);g.drawLine(left,top,left,bottom,1.f);g.drawLine(right,top,right,bottom,1.f);
        g.drawLine(left,bottom,101,bottom,1.f);g.drawLine(291,bottom,right,bottom,1.f);
        print(g,"Bus Compressor",101,bottom-9,190,18,14.f,true);
        for(const auto& d:dials)drawScale(g,d);
        // Subordinate utility strip: these are existing plug-in functions, not imitation hardware controls.
        g.setColour(color(0xff252723));g.fillRect(20,573,width-40,25);
        g.setColour(color(0xff5b5e55));g.drawHorizontalLine(573,20.f,float(width-20));

    }
    void drawMeter(juce::Graphics& g){
        const juce::Rectangle<float> frame(52,29,288,145);
        g.setColour(color(0xc0000000));g.fillRect(frame.translated(2,4));
        g.setGradientFill(juce::ColourGradient(color(0xff5a5c55),52,29,color(0xff11130f),340,174,false));g.fillRect(frame);
        auto inner=frame.reduced(5);g.setColour(color(0xff131511));g.fillRect(inner);
        g.setGradientFill(juce::ColourGradient(color(0xff393a34),57,35,color(0xff20221e),335,169,false));g.fillRect(inner.reduced(2));
        juce::Rectangle<float> window(65,43,262,99);
        g.setColour(color(0xff10120f));g.fillRect(window.expanded(3));
        g.setGradientFill(juce::ColourGradient(color(0xff292b26),65,43,color(0xff1a1c19),327,142,false));g.fillRect(window);
        const float cx=196,cy=171,r=101,start=-55,end=55;
        g.saveState();g.reduceClipRegion(window.toNearestInt());
        for(int v=0;v<=20;v+=4){
            const float a=start+(end-start)*float(v)/20.f;
            const auto outer=radial(cx,cy,r,a),innerTick=radial(cx,cy,r-11,a);
            g.setColour(ink);g.drawLine(outer.x,outer.y,innerTick.x,innerTick.y,1.4f);
            const auto t=radial(cx,cy,r+14,a);print(g,juce::String(v),t.x-15,t.y-8,30,16,12.f);
        }
        print(g,"dB",cx-22,105,44,12,9.5f,true);
        print(g,"COMPRESSION",cx-70,118,140,15,11.5f,true);
        const float a=start+(end-start)*juce::jlimit(0.f,1.f,gr/20.f);
        const auto tip=radial(cx,cy,r-5,a);
        g.setColour(color(0xffe4dfcd));g.drawLine(cx,cy,tip.x,tip.y,1.6f);
        // Slight glass reflection, intentionally faint for meter legibility.
        g.setGradientFill(juce::ColourGradient(color(0x12ffffff),65,43,color(0x00ffffff),65,98,false));
        g.fillRect(window);g.restoreState();
        g.setColour(color(0xff65685f));g.drawRect(window,.7f);
        // Meter zero-adjust screw in the lower bezel, non-interactive as on the reference.
        g.setColour(color(0xff191b17));g.fillEllipse(191,151,10,10);g.setColour(color(0xff51544d));g.drawEllipse(191,151,10,10,.7f);
        g.drawLine(193,159,199,153,1.f);
    }
public:
    explicit ConsolePanel(LabProcessor& owner):p(owner){
        setLookAndFeel(&look);setSize(width,height);prepareFace();
        for(size_t i=0;i<dials.size();++i){
            const auto& d=dials[i];auto& k=knobs[i];
            k.setSliderStyle(juce::Slider::RotaryHorizontalVerticalDrag);k.setTextBoxStyle(juce::Slider::NoTextBox,false,0,0);
            k.setRotaryParameters(radians(d.start)+2*pi,radians(d.end)+2*pi,true);
            k.setComponentID(d.id);k.setName(d.caption);k.setTitle(d.caption);k.setTooltip(d.caption);
            k.setScrollWheelEnabled(true);k.setMouseDragSensitivity(i>=2?100:180);k.setWantsKeyboardFocus(true);
            k.setPopupDisplayEnabled(true,true,this);
            addAndMakeVisible(k);k.setBounds(int(d.x)-38,int(d.y)-38,76,76);
            if(i<4)attachments[i]=std::make_unique<VA::SliderAttachment>(p.parameters(),d.id,k);
        }
        knobs[0].setTooltip("Threshold: hardware dial -15 to +15; calibrated nominal DAW threshold -41 to -11 dBFS.");
        knobs[0].textFromValueFunction=[](double v){return juce::String(v+26.,1)+" ("+juce::String(v,1)+" dBFS)";};
        knobs[0].setDoubleClickReturnValue(true,-26.0);
        knobs[1].setDoubleClickReturnValue(true,0.0);
        knobs[2].setDoubleClickReturnValue(true,3.0);
        knobs[3].setDoubleClickReturnValue(true,4.0);
        auto& r=knobs[4];r.setRange(0,3,1);r.setDoubleClickReturnValue(true,2);
        r.textFromValueFunction=[](double v){constexpr std::array<const char*,4> names{"1.5:1","2:1","4:1","10:1"};return juce::String(names[size_t(juce::jlimit(0,3,juce::roundToInt(v)))]);};
        ratioAttachment=std::make_unique<juce::ParameterAttachment>(*p.parameters().getParameter("ratio"),[this](float value){
            knobs[4].setValue(ratioEngineToPanel[size_t(juce::jlimit(0,3,juce::roundToInt(value)))],juce::dontSendNotification);
        },nullptr);
        r.onDragStart=[this]{ratioDragging=true;ratioAttachment->beginGesture();};
        r.onDragEnd=[this]{ratioDragging=false;ratioAttachment->endGesture();};
        r.onValueChange=[this]{const float value=float(ratioPanelToEngine[size_t(juce::jlimit(0,3,juce::roundToInt(knobs[4].getValue())))]);
            if(ratioDragging)ratioAttachment->setValueAsPartOfGesture(value);else ratioAttachment->setValueAsCompleteGesture(value);};
        ratioAttachment->sendInitialUpdate();
        addAndMakeVisible(in);in.setBounds(247,459,68,68);
        inAttachment=std::make_unique<juce::ParameterAttachment>(*p.parameters().getParameter("bypass"),[this](float v){in.setToggleState(v<.5f,juce::dontSendNotification);},nullptr);
        in.onClick=[this]{inAttachment->setValueAsCompleteGesture(in.getToggleState()?0.f:1.f);};inAttachment->sendInitialUpdate();
        noise.setComponentID("noise");
        noise.setTooltip("Circuit noise, power supply hum and hiss");
#if VCA_VARIANCE==3
        addChildComponent(drawer);drawer.setBounds(20,384,width-40,183);drawer.setVisible(false);
        addAndMakeVisible(settings);settings.setComponentID("settings");
        settings.setTitle("Extra settings");settings.setTooltip("Show or hide voicing, noise, sidechain filter, blend and Crush");
        settings.setBounds(20,573,width-40,25);settings.setClickingTogglesState(true);
        settings.setColour(juce::TextButton::buttonColourId,color(0xff252723));
        settings.setColour(juce::TextButton::buttonOnColourId,color(0xff494c43));
        settings.setColour(juce::TextButton::textColourOffId,ink);
        settings.setColour(juce::TextButton::textColourOnId,ink);
        settings.setButtonText(juce::String::fromUTF8("Settings  \xe2\x96\xbc"));
        settings.onClick=[this]{
            const bool open=settings.getToggleState();drawer.setVisible(open);
            if(open)drawer.toFront(false);
            settings.setButtonText(juce::String::fromUTF8(open?"Settings  \xe2\x96\xb2":"Settings  \xe2\x96\xbc"));
        };
        drawer.addAndMakeVisible(noise);drawer.addAndMakeVisible(mix);drawer.addAndMakeVisible(xlogic);
        noise.setBounds(246,10,94,26);mix.setBounds(12,10,110,26);xlogic.setBounds(130,10,105,26);
        mix.setComponentID("gseries");
        mix.setTooltip("G-Series: fixed 1% VCA pair mismatch; original timing circuit");
        xlogic.setComponentID("xlogic");
        xlogic.setTooltip("X-Logic: single trimmed THAT2181A per VCA, matched low-loss signal caps");
        drawer.addAndMakeVisible(schpf);schpf.setComponentID("schpf");schpf.setTitle("Sidechain high-pass filter");
        schpf.setTooltip("Switches a modeled film capacitor in series with C18 before the rectifier");
        schpf.addItemList(juce::StringArray{"Off","60 Hz","100 Hz","150 Hz"},1);
        schpf.setBounds(165,55,174,26);
        hpAttachment=std::make_unique<VA::ComboBoxAttachment>(p.parameters(),"schpf",schpf);
        drawer.addAndMakeVisible(blendSlider);blendSlider.setComponentID("blend");blendSlider.setTitle("Blend");
        blendSlider.setTooltip("0% phase-aligned uncompressed reference; 100% processed compressor output");
        blendSlider.setSliderStyle(juce::Slider::LinearHorizontal);
        blendSlider.setTextBoxStyle(juce::Slider::TextBoxRight,false,62,24);
        blendSlider.setColour(juce::Slider::trackColourId,color(0xffada58d));
        blendSlider.setColour(juce::Slider::thumbColourId,color(0xffe3d7bb));
        blendSlider.setColour(juce::Slider::textBoxTextColourId,ink);
        blendSlider.setColour(juce::Slider::textBoxBackgroundColourId,color(0xff222420));
        blendSlider.setColour(juce::Slider::textBoxOutlineColourId,color(0xff777970));
        blendSlider.setTextValueSuffix("%");blendSlider.setDoubleClickReturnValue(true,100.);
        blendSlider.setBounds(99,93,240,36);
        blendAttachment=std::make_unique<VA::SliderAttachment>(p.parameters(),"blend",blendSlider); 
        drawer.addAndMakeVisible(crushButton);crushButton.setComponentID("crushEnabled");
        crushButton.setBounds(12,144,110,28);crushButton.setClickingTogglesState(true);
        crushButton.setTooltip("Independent, stereo-linked 2N5457 FET compression after the VCA");
        drawer.addChildComponent(crushMode);crushMode.setComponentID("crushMode");crushMode.setTitle("Crush Mode");
        crushMode.addItemList(juce::StringArray{"Crush 1","Crush 2","Crush 3"},1);
        crushMode.setBounds(165,144,174,28);crushMode.setTooltip("46% / 48% / 49% AC drain-to-gate feedback; relative even/odd coloration");
        crushModeAttachment=std::make_unique<VA::ComboBoxAttachment>(p.parameters(),"crushMode",crushMode);
        drawer.addChildComponent(crushBlendSlider);crushBlendSlider.setComponentID("crushBlend");crushBlendSlider.setTitle("Crush Blend");
        crushBlendSlider.setSliderStyle(juce::Slider::LinearHorizontal);
        crushBlendSlider.setTextBoxStyle(juce::Slider::TextBoxRight,false,62,24);
        for(auto id:{juce::Slider::trackColourId,juce::Slider::thumbColourId,juce::Slider::textBoxTextColourId,juce::Slider::textBoxBackgroundColourId,juce::Slider::textBoxOutlineColourId})
            crushBlendSlider.setColour(id,blendSlider.findColour(id));
        crushBlendSlider.setTextValueSuffix("%");crushBlendSlider.setDoubleClickReturnValue(true,100.);
        crushBlendSlider.setBounds(106,179,233,36);
        crushBlendSlider.setTooltip("Blend the additional FET-processed signal with the already VCA-compressed path");
        crushBlendAttachment=std::make_unique<VA::SliderAttachment>(p.parameters(),"crushBlend",crushBlendSlider);
        crushEnableAttachment=std::make_unique<juce::ParameterAttachment>(*p.parameters().getParameter("crushEnabled"),[this](float v){
            crushButton.setToggleState(v>.5f,juce::dontSendNotification);showCrush(v>.5f);
        },nullptr);
        crushButton.onClick=[this]{crushEnableAttachment->setValueAsCompleteGesture(crushButton.getToggleState()?1.f:0.f);};
        crushEnableAttachment->sendInitialUpdate();
        gAttachment=std::make_unique<juce::ParameterAttachment>(*p.parameters().getParameter("gseries"),[this](float v){gRequested=v>.5f;syncModeButtons();},nullptr);
        xAttachment=std::make_unique<juce::ParameterAttachment>(*p.parameters().getParameter("xlogic"),[this](float v){xRequested=v>.5f;syncModeButtons();},nullptr);
        mix.onClick=[this]{bool on=mix.getToggleState();if(on)xAttachment->setValueAsCompleteGesture(0.f);gAttachment->setValueAsCompleteGesture(on?1.f:0.f);syncModeButtons();};
        xlogic.onClick=[this]{bool on=xlogic.getToggleState();if(on)gAttachment->setValueAsCompleteGesture(0.f);xAttachment->setValueAsCompleteGesture(on?1.f:0.f);syncModeButtons();};
        gAttachment->sendInitialUpdate();xAttachment->sendInitialUpdate();
#else
        addAndMakeVisible(noise);addAndMakeVisible(mix);
        noise.setBounds(25,573,114,25);mix.setBounds(145,573,115,25);
        mix.setComponentID("mix");mix.setTooltip("Optional console mix amplifier");
        miA=std::make_unique<VA::ButtonAttachment>(p.parameters(),"mix",mix);
#endif
        nA=std::make_unique<VA::ButtonAttachment>(p.parameters(),"noise",noise);
        startTimerHz(40);
    }
    ~ConsolePanel() override{stopTimer();for(auto& k:knobs){k.onValueChange=nullptr;k.onDragStart=nullptr;k.onDragEnd=nullptr;}in.onClick=nullptr;
#if VCA_VARIANCE==3
        settings.onClick=nullptr;mix.onClick=nullptr;xlogic.onClick=nullptr;crushButton.onClick=nullptr;
#endif
        setLookAndFeel(nullptr);}
    void paint(juce::Graphics& g) override{g.drawImageAt(face,0,0);drawMeter(g);}
};
} // namespace e26panel

class LabEditor final : public juce::AudioProcessorEditor {
    e26panel::ConsolePanel panel;
public:
    explicit LabEditor(LabProcessor& p):AudioProcessorEditor(p),panel(p){
        addAndMakeVisible(panel);setResizable(true,true);
        setResizeLimits(314,juce::roundToInt(e26panel::height*.8),784,e26panel::height*2);
        if(auto* c=getConstrainer())c->setFixedAspectRatio(double(e26panel::width)/double(e26panel::height));
        setSize(e26panel::width,e26panel::height);
    }
    void resized() override{
        const float s=juce::jmin(float(getWidth())/float(e26panel::width),float(getHeight())/float(e26panel::height));
        const float x=(float(getWidth())-float(e26panel::width)*s)*.5f,y=(float(getHeight())-float(e26panel::height)*s)*.5f;
        panel.setTransform(juce::AffineTransform::scale(s).translated(x,y));
    }
    void paint(juce::Graphics& g) override{g.fillAll(e26panel::color(0xff31322f));}
};
