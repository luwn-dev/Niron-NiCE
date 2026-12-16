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
/* Same-wire recency implementations. 0 retains the original memmove.
 * Nonzero powers of two select circular blocks, without changing NZX1. */
#ifndef NZX_RECENCY_BLOCK
#define NZX_RECENCY_BLOCK 0
#endif
#if NZX_RECENCY_BLOCK != 0 && NZX_RECENCY_BLOCK != 16 && NZX_RECENCY_BLOCK != 32 && NZX_RECENCY_BLOCK != 64
#error NZX_RECENCY_BLOCK must be 0, 16, 32 or 64
#endif
/* Same-wire, optional fixed short prefix move; zero is the default.
 * Compiles to direct constant-offset stores when code <= threshold. */
#ifndef NZX_RECENCY_SMALL
#define NZX_RECENCY_SMALL 0
#endif
#if NZX_RECENCY_SMALL != 0 && NZX_RECENCY_SMALL != 8 && NZX_RECENCY_SMALL != 16
#error NZX_RECENCY_SMALL must be 0, 8 or 16
#endif
#if NZX_RECENCY_SMALL && NZX_RECENCY_BLOCK
#error Select either a small-index fast path or circular-block profile
#endif
/* Separate offline format. Same disjoint-buffer and staging rules as NZR1. */
typedef struct {
    nzr_workspace tables;
    uint16_t order[4096];
#if NZX_RECENCY_BLOCK
    uint8_t heads[4096 / NZX_RECENCY_BLOCK];
#endif
} nzx_workspace;
int nzx_decode(nzx_workspace *workspace, const uint8_t *frame, size_t size,
               uint8_t *output, size_t output_size);
#endif
#endif
