#pragma once
#include "data.h"
#include <seal/seal.h>

namespace he_str {
using EncryptedQuery = std::vector<seal::Ciphertext>;
using EncryptedMatches = std::vector<seal::Ciphertext>;

seal::SEALContext make_context(std::size_t degree, int plain_modulus_bits);
EncryptedQuery encrypt_query(const Query& query, seal::BatchEncoder& encoder,
                             seal::Encryptor& encryptor);
std::vector<SampleId> decrypt_matches(const EncryptedMatches& matches,
                                      const std::vector<SampleId>& ids,
                                      seal::BatchEncoder& encoder,
                                      seal::Decryptor& decryptor);
}  // namespace he_str
