/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NZR_DECODE_H
#define NIRON_NZR_DECODE_H
#include <stddef.h>
#include <stdint.h>

enum { NZR_STREAMS = 5, NZR_SLOTS = 4096 };
typedef struct {
    uint32_t slots[NZR_STREAMS][NZR_SLOTS];
} nzr_workspace;

/* Research split-8 profile. Caller provides disjoint buffers and workspace.
 * Returns zero on success, one on malformed input or wrong output size.
 * The output is staging storage and may contain a prefix on error. */
int nzr_decode(nzr_workspace *workspace, const uint8_t *frame, size_t size,
               uint8_t *output, size_t output_size);
#endif
