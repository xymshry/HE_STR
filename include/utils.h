#pragma once
#include <cstddef>

namespace he_str {
bool eligible(std::size_t total, std::size_t observed, std::size_t max_missing);
}  // namespace he_str
