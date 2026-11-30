/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NICE_EXACT_H
#define NIRON_NICE_EXACT_H
#include "niron_nice.h"
#ifdef __cplusplus
extern "C" {
#endif
#define NIRON_NICE_MR_MAX_FIELDS 64u
/* Caller-owned, initialized once by mr64_init, immutable afterwards.
 * Not a serialized or externally trusted structure. All arrays/buffers
 * and result objects must be live, disjoint, and of the indicated extent.
 * Failure leaves output unchanged. Requires size_t >= 32 bits. */
typedef struct {
    uint64_t radix[NIRON_NICE_MR_MAX_FIELDS];
    uint64_t reciprocal[NIRON_NICE_MR_MAX_FIELDS];
    uint64_t max_rank;
    unsigned count, width;
} niron_nice_mr64;
/* Radices >= 1, product <= 2^64, count <= 64.
 * Empty schema has one state (zero bits). Radix 2^64 as one field
 * is not representable in this API; two radix-2^32 fields are supported. */
int niron_nice_mr64_init(niron_nice_mr64 *plan, const uint64_t *radix, unsigned count);
int niron_nice_mr64_rank(const niron_nice_mr64 *plan, const uint64_t *digits, uint64_t *rank);
int niron_nice_mr64_unrank(const niron_nice_mr64 *plan, uint64_t rank, uint64_t *digits);
/* LSB-first exact-width packing; preserves all bits outside the field.
 * No frame metadata: decoder must already know schema and bit offset. */
int niron_nice_mr64_encode(const niron_nice_mr64 *plan, const uint64_t *digits,
                          uint8_t *dst, size_t capacity, size_t bit_offset);
int niron_nice_mr64_decode(const niron_nice_mr64 *plan, const uint8_t *src,
                          size_t len, size_t bit_offset, uint64_t *digits);
/* Conditional category rank: n<=8, exactly s nonzero categories 1..20.
 * Payload bytes are separate. n and s must be known to both endpoints.
 * Output width is ceil(log2(binomial(n,s)*20^s)), zero for one state. */
int niron_nice_sparse8_width(unsigned n, unsigned s, unsigned *width);
int niron_nice_sparse8_rank(unsigned n, unsigned s, const uint8_t *categories, uint64_t *rank);
int niron_nice_sparse8_unrank(unsigned n, unsigned s, uint64_t rank, uint8_t *categories);
#ifdef __cplusplus
}
#endif
#endif
