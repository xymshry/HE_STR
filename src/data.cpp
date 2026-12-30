#include "data.h"
#include <stdexcept>

namespace he_str {
Query load_query(const std::string&) {
    // TODO: 保留微变异标签，规范化无序对，拒绝单等位基因和多条输入。
    throw std::logic_error("load_query: not implemented");
}

Batch load_batch(const std::string&, std::size_t, std::size_t) {
    // TODO: 按稳定的人员编号顺序读取 SQLite，保留尾批有效行数。
    throw std::logic_error("load_batch: not implemented");
}
}  // namespace he_str
