#pragma once
#include "data.h"
#include <map>

namespace he_str {
using Frequencies = std::vector<std::map<std::string, double>>;

struct Statistics {
    std::optional<double> log10_rmp;
    std::optional<double> log10_lr_per_hit;
    std::optional<double> expected_matches;
    std::optional<double> p_any;
};

Statistics evaluate(const Query& query, const Frequencies& frequencies,
                    std::size_t searched, std::size_t hits);
}  // namespace he_str
