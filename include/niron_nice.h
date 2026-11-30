/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NICE_H
#define NIRON_NICE_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum { NIRON_NICE_OK=0, NIRON_NICE_INVALID=2, NIRON_NICE_LIMIT=3 };
enum { NIRON_NICE_RAW=0, NIRON_NICE_DENSE=1, NIRON_NICE_PREFIX=2,
       NIRON_NICE_MASK=3, NIRON_NICE_B5=4, NIRON_NICE_BLOCK=5 };
#define NIRON_NICE_MAX_RECORDS 21845u
#define NIRON_NICE_ALL 31u
/* Buffers and scalar outputs must be live, disjoint, and valid for their
   declared lengths. Inputs immutable throughout the call. NULL is legal
   only for an empty byte buffer. On failure destination and result scalars
   are unchanged. Frame format is experimental Genesis A0/A2, not stable. */
int niron_nice_bound(size_t count, size_t *bytes);
int niron_nice_plan(const uint8_t *src, size_t len, unsigned mask,
                    unsigned *mode, size_t *bytes);
int niron_nice_encode(const uint8_t *src, size_t len, unsigned mask,
                      uint8_t *dst, size_t capacity, size_t *written);
int niron_nice_validate(const uint8_t *src, size_t len, size_t *count);
int niron_nice_decode(const uint8_t *src, size_t len, uint8_t *dst,
                      size_t capacity, size_t *written);
#ifdef __cplusplus
}
#endif
#endif
