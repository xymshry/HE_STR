#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace he_str {
using Genotype = std::array<std::string, 2>;
using SampleId = std::int64_t;

struct Query {
    // 按面板顺序存放，缺失整个位点用 std::nullopt。
    std::vector<std::optional<Genotype>> loci;
};

struct Batch {
    std::vector<SampleId> ids;
    std::vector<std::vector<Genotype>> rows;
};

Query load_query(const std::string& path);
Batch load_batch(const std::string& database, std::size_t offset, std::size_t limit);
}  // namespace he_str
