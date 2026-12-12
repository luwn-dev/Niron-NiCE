/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NIRON_NZR_DECODE_H
#define NIRON_NZR_DECODE_H
#include <stddef.h>
#include <stdint.h>

/* Experimental build-time profiles. Compile every translation unit with the
 * same flags; these profiles do not change the NZR1 wire representation. */
#ifndef NZR_COMPACT_TABLES
#define NZR_COMPACT_TABLES 0
#endif
#ifndef NZR_INTERVALS
#define NZR_INTERVALS 0
#endif
#if NZR_INTERVALS && NZR_COMPACT_TABLES
#error Select either interval or compact tables
#endif
#ifndef NZR_CRC_SLICE4
#define NZR_CRC_SLICE4 0
#endif
#ifndef NZR_BOUNDED_RENORM
#define NZR_BOUNDED_RENORM 0
#endif
enum { NZR_STREAMS = 5, NZR_SLOTS = 4096 };
#if NZR_INTERVALS
typedef uint16_t nzr_slot;
#elif NZR_COMPACT_TABLES
typedef uint8_t nzr_slot;
#else
typedef uint32_t nzr_slot;
#endif
typedef struct {
#if NZR_INTERVALS
    nzr_slot slots[NZR_STREAMS][256];
#else
    nzr_slot slots[NZR_STREAMS][NZR_SLOTS];
#endif
#if NZR_COMPACT_TABLES
    uint32_t entries[NZR_STREAMS][256];
#endif
} nzr_workspace;

/* Research split-8 profile. Caller provides disjoint buffers and workspace.
 * Returns zero on success, one on malformed input or wrong output size.
 * The output is staging storage and may contain a prefix on error. */
int nzr_decode(nzr_workspace *workspace, const uint8_t *frame, size_t size,
               uint8_t *output, size_t output_size);

#ifdef NZX_EXPERIMENT
/* Separate offline format. Same disjoint-buffer and staging rules as NZR1. */
typedef struct {
    nzr_workspace tables;
    uint16_t order[4096];
} nzx_workspace;
int nzx_decode(nzx_workspace *workspace, const uint8_t *frame, size_t size,
               uint8_t *output, size_t output_size);
#endif
#endif
