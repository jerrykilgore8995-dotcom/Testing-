#pragma once

#include <array>
#include <memory>

namespace dse {

enum class Mode { stock, vocal, boom };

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

private:
    struct State;
    std::unique_ptr<State> state;
};

}
