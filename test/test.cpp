#include "crypto.h"
#include "utils.h"
#include <iostream>

int main() {
    const auto context = he_str::make_context(8192, 20);
    if (seal::BatchEncoder(context).slot_count() != 8192) return 1;
    if (!he_str::eligible(17, 15, 2) || he_str::eligible(17, 14, 2)) return 2;
    if (!he_str::eligible(15, 13, 2) || he_str::eligible(15, 12, 2)) return 3;
    if (he_str::eligible(17, 0, 17) || he_str::eligible(17, 18, 2)) return 4;
    // TODO: 随机抽取一条合成记录，与明文基线对照，单独测试已观测位点冲突。
    std::cout << "BFV context and missing-locus checks passed.\n";
    return 0;
}
