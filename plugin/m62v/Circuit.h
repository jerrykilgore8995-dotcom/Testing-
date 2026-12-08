#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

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
        ground = -1, coilIn, input, wiper, coupling, drain, source, gate,
        base1, collector12, emitter1, emitter2, attenuator, output, coilOut,
        distanceNode, detectorIn, base3, collector3, emitter3, base4, collector4,
        emitter4, base5, collector5, emitter5, base6, emitter6, base7, emitter7,
        control, base8, collector8, emitter8, aux, railB, size
    };
    using Vector = std::array<double, size>;
    using Matrix = std::array<Vector, size>;
    struct Branch { Node a, b; double value, pastV = 0, pastI = 0; };
    struct Bipolar { Node c, b, e; bool pnp; };

    void resistor(Node, Node, double);
    void cap(Node, Node, double);
    void inductor(Node, Node, double, double);
    void bipolars();
    void fet();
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
    std::array<Branch, 4> inductors{};
    std::array<double, 4> inductorResistance{};
    std::size_t capCount = 0, indCount = 0;
    std::array<std::array<int, size>, size> below{}, right{};
    std::array<int, size> nBelow{}, nRight{};
    std::uint64_t rejected = 0;
};
}
