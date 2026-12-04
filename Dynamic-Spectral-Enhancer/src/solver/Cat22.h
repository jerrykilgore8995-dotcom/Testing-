#pragma once

#include <array>
#include <memory>
#include <vector>

namespace dse {

enum class Mode { stock, vocal, boom };

// Small-signal matrices for an offline analysis of the actual native
// device laws. Rows and columns are in the generated deck node order.
struct LinearReference {
    std::vector<double> conductance, capacitance, source;
    int input{}, pin4{}, linePrimary{};
};

class Cat22 {
public:
    Cat22();
    ~Cat22();
    Cat22(Cat22&&) noexcept;
    Cat22& operator=(Cat22&&) noexcept;

    // One circuit instance per channel. Input and output are volts.
    bool prepare(double sampleRate, Mode mode, double prewarpHz = 0.0);
    double tick(double inputVolts) noexcept;
    double moduleOutput() const noexcept;
    double moduleInput() const noexcept;
    std::array<double, 4> bandCurrents() const noexcept;
    unsigned failures() const noexcept;
    unsigned iterations() const noexcept;
    unsigned factorizations() const noexcept;
    unsigned subdivisions() const noexcept;

    // Uses a separate operating-point solve. Call from offline tools.
    static bool linearReference(Mode mode, LinearReference& output);

private:
    struct State;
    std::unique_ptr<State> state;
};

}
