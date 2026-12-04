#include "Cat22.h"

#include <array>
#include <bit>
#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string_view>

int main(int argc, char** argv) {
    if (argc != 3) {
        std::cerr << "Usage: Cat22LinearReference mode output.bin\n";
        return 2;
    }
    int mode = -1;
    const std::string_view argument(argv[1]);
    const auto parsed = std::from_chars(argument.data(), argument.data() + argument.size(), mode);
    if (parsed.ec != std::errc() || parsed.ptr != argument.data() + argument.size() || mode < 0 || mode > 2)
        return 2;
    dse::LinearReference data;
    if (!dse::Cat22::linearReference(static_cast<dse::Mode>(mode), data))
        return 3;
    std::ofstream output(argv[2], std::ios::binary);
    if (!output)
        return 4;
    static_assert(sizeof(double) == 8);
    static_assert(std::endian::native == std::endian::little);
    const std::array<std::int32_t, 4> header{
        static_cast<std::int32_t>(data.source.size()), data.input, data.pin4, data.linePrimary
    };
    output.write(reinterpret_cast<const char*>(header.data()), sizeof(header));
    for (const auto* field : {&data.conductance, &data.capacitance, &data.source})
        output.write(reinterpret_cast<const char*>(field->data()),
                     static_cast<std::streamsize>(field->size() * sizeof(double)));
    output.close();
    return output ? 0 : 4;
}
