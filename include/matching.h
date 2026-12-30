#pragma once
#include "crypto.h"

namespace he_str {
// 服务端仅接收密文查询、参考批次和计算上下文，接口不接收私钥。
EncryptedMatches match_batch(const EncryptedQuery& query, const Batch& batch,
                             const seal::SEALContext& context);
}  // namespace he_str
