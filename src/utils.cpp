#include "utils.h"

namespace he_str {
bool eligible(std::size_t total, std::size_t observed, std::size_t max_missing) {
    return total > 0 && max_missing < total && observed <= total &&
           total - observed <= max_missing;
}
}  // namespace he_str
