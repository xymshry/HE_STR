#include "crypto.h"
#include <exception>
#include <iostream>

int main() {
    try {
        // TODO: 读取 config.json 和 query.json，校验单条查询。
        const auto context = he_str::make_context(8192, 20);
        std::cout << "HE_STR | Microsoft SEAL " << SEAL_VERSION
                  << " | BFV slots: " << seal::BatchEncoder(context).slot_count() << '\n';
        // TODO: 客户端加密 -> 服务端逐批匹配 -> 客户端解密、统计并输出。
        std::cout << "Skeleton ready. No STR search was performed.\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
