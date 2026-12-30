#include "evaluation.h"
#include <stdexcept>

namespace he_str {
Statistics evaluate(const Query&, const Frequencies&, std::size_t, std::size_t) {
    // TODO: 仅对已观测位点累加对数概率。未知频率不可用，风险与命中分开报告。
    throw std::logic_error("evaluate: not implemented");
}
}  // namespace he_str
