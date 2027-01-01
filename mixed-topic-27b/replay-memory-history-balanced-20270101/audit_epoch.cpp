#include "labnn/replay_epoch.h"

#include <array>
#include <iostream>
#include <stdexcept>

int main() {
    constexpr size_t rows = 3200, draws = 800 * 16;
    static_assert(draws % rows == 0);
    labnn::ReplayEpoch sampler(rows, 12);
    std::array<size_t, rows> seen{};
    for (size_t draw = 0; draw < draws; ++draw) {
        const auto row = sampler(draw);
        if (seen.at(row)++ != draw / rows)
            throw std::runtime_error("epoch repeats or omits a row");
    }
    std::cout << "12800 attempts: 3200 unique rows per epoch, four epochs\n";
}
