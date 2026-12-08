#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace m62v
{
struct Port
{
    double sourceOhms = 150.0;
    double loadOhms = 10000.0;
    int distance = 1; // 6, 12, 18 inches
    bool lowInput = true;
    int output = 0; // low microphone, high microphone, aux
};

class Circuit
{
public:
    void prepare(double sampleRate, Port);
    void setInputLevel(double dial);
    void setDistance(int position);
    double tick(double sourceVolts);
    double controlVolts() const;
    std::uint64_t failures() const { return rejected; }

    static double potFraction(double dial);
    static double rmsAtFullScale(double dbu) noexcept;

private:
    enum Node
    {
        ground = -1, c1j, b1j, c2j, b2j, c3j, b3j, c4j, b4j,
        c5j, b5j, c6j, b6j, e6j, c7j, b7j, e7j, c8j, b8j,
        coilIn, input, wiper, coupling, drain, source, gate,
        base1, collector12, emitter1, emitter2, attenuator, output, coilOut,
        distanceNode, detectorIn, base3, collector3, emitter3, base4, collector4,
        emitter4, base5, collector5, emitter5, base6, emitter6, base7, emitter7,
        control, base8, collector8, emitter8, aux, railB, size
    };
    using Vector = std::array<double, size>;
    using Matrix = std::array<Vector, size>;
    struct Branch { Node a, b; double value, pastV = 0, pastI = 0; };
    struct Bipolar { Node c, b, e, cj, bj, ej; bool pnp; };
    static constexpr std::array<Bipolar,8> devices{{
        {collector12,base1,emitter1,c1j,b1j,emitter1,false},
        {collector12,emitter1,emitter2,c2j,b2j,emitter2,false},
        {collector3,base3,emitter3,c3j,b3j,emitter3,false},
        {collector4,base4,emitter4,c4j,b4j,emitter4,false},
        {collector5,base5,emitter5,c5j,b5j,emitter5,false},
        {control,base6,emitter6,c6j,b6j,e6j,true},
        {control,base7,emitter7,c7j,b7j,e7j,true},
        {collector8,base8,emitter8,c8j,b8j,emitter8,false}
    }};
    struct ChargeState
    {
        double history = 0, trial = 0, dbe = 0, dbc = 0;
        Node base = ground, emitter = ground, collector = ground;
    };

    void resistor(Node, Node, double);
    void cap(Node, Node, double);
    void inductor(Node, Node, double, double);
    void bipolars(bool transient);
    void fet(bool transient);
    void stampDevice(Node, Node, Node, Node, Node, double, double, double, double);
    struct Flow { double intercept, gbe, gbc; };
    Flow chargeFlow(ChargeState&, Node, Node, Node, double, double, double, double);
    void analyzePattern();
    bool solve(double inputVolts, bool dc);
    void network(bool dc);
    void updateCompanion();
    void updateHistory();
    double voltage(Node) const;
    void conductance(Matrix&, Node, Node, double);
    void current(Node, Node, double);
    void jacobian(Node, Node, Node, double);

    Port port{};
    double dt = 0, inputConductance = 0, potTop = 0, potBottom = 0;
    double currentDial = -1.0;
    Matrix linear{}, matrix{}, companion{};
    Vector bias{}, rhs{}, x{};
    std::array<Branch, 40> capacitors{};
    std::array<ChargeState, 18> deviceCharge{};
    std::array<Branch, 4> inductors{};
    std::array<double, 4> inductorResistance{};
    std::size_t capCount = 0, indCount = 0;
    struct Update { int target, pivotEntry; };
    struct LowerRow { int row, entry; std::vector<Update> updates; };
    std::array<std::vector<LowerRow>, size> elimination;
    std::array<std::array<int, size>, size> below{}, right{}, offsets{}, rightOffsets{};
    std::array<int, size> diagonal{}, order{};
    std::array<std::array<std::array<int,3>,3>,devices.size()> bipolarOffsets{};
    std::vector<std::array<int,2>> entries;
    std::array<double, size*size> coefficients{}, linearCoefficients{};
    bool patternReady = false, linearDirty = true;
    std::array<int, size> nBelow{}, nRight{};
    std::uint64_t rejected = 0;
};
}
