#include "matching.h"
#include <stdexcept>

namespace he_str {
EncryptedMatches match_batch(const EncryptedQuery&, const Batch&, const seal::SEALContext&) {
    // TODO: 只跳过查询缺失的位点。任一已观测位点冲突都必须排除该记录。
    throw std::logic_error("match_batch: not implemented");
}
}  // namespace he_str
