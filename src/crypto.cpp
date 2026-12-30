#include "crypto.h"
#include <stdexcept>

namespace he_str {
seal::SEALContext make_context(std::size_t degree, int plain_modulus_bits) {
    seal::EncryptionParameters params(seal::scheme_type::bfv);
    params.set_poly_modulus_degree(degree);
    params.set_coeff_modulus(seal::CoeffModulus::BFVDefault(degree));
    params.set_plain_modulus(seal::PlainModulus::Batching(degree, plain_modulus_bits));
    seal::SEALContext context(params);
    if (!context.parameters_set() || !context.first_context_data()->qualifiers().using_batching)
        throw std::invalid_argument("Invalid BFV batching parameters");
    return context;
}

EncryptedQuery encrypt_query(const Query&, seal::BatchEncoder&, seal::Encryptor&) {
    // TODO: 客户端编码分型和缺失标记并加密。
    throw std::logic_error("encrypt_query: not implemented");
}

std::vector<SampleId> decrypt_matches(const EncryptedMatches&, const std::vector<SampleId>&,
                                      seal::BatchEncoder&, seal::Decryptor&) {
    // TODO: 仅在客户端解密，排除补位槽并返回全部命中编号。
    throw std::logic_error("decrypt_matches: not implemented");
}
}  // namespace he_str
