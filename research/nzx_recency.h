/* SPDX-License-Identifier: Apache-2.0
 * Internal NZX1 recency primitives. Caller validates code < 4096 and
 * window in {0,16,64,256,1024,4096}. The logical permutation is identical
 * to the original array implementation. */
#ifndef NIRON_NZX_RECENCY_H
#define NIRON_NZX_RECENCY_H
#include "nzr_decode.h"
#include <string.h>

static void nzx_order_reset(nzx_workspace *w, unsigned window) {
    if (!window) return;
    for (unsigned i = 0; i < 4096; ++i) w->order[i] = (uint16_t)i;
#if NZX_RECENCY_BLOCK
    memset(w->heads, 0, sizeof w->heads);
#endif
}

static unsigned nzx_order_peek(const nzx_workspace *w, unsigned window,
                               unsigned index) {
    if (!window) return index;
#if NZX_RECENCY_BLOCK
    if (window >= NZX_RECENCY_BLOCK && index < window) {
        const unsigned block = index / NZX_RECENCY_BLOCK;
        const unsigned slot = (w->heads[block] + index) & (NZX_RECENCY_BLOCK - 1u);
        return w->order[block * NZX_RECENCY_BLOCK + slot];
    }
#endif
    return w->order[index];
}

static unsigned nzx_order_take(nzx_workspace *w, unsigned window, unsigned code) {
    if (!window) return code;
    const unsigned selected = nzx_order_peek(w, window, code);
    if (!code) return selected;
    if (code >= window) {
        w->order[code] = (uint16_t)nzx_order_peek(w, window, window - 1u);
        code = window - 1u;
    }
#if NZX_RECENCY_BLOCK
    if (window >= NZX_RECENCY_BLOCK) {
        /* Each fully covered block receives the prior block's old last
         * element at its front. Rotating its head replaces precisely that
         * outgoing element. Only the final partial block needs movement. */
        const unsigned b = code / NZX_RECENCY_BLOCK;
        const unsigned k = code & (NZX_RECENCY_BLOCK - 1u);
        uint16_t carry = (uint16_t)selected;
        for (unsigned j = 0; j < b; ++j) {
            const unsigned last = (w->heads[j] + NZX_RECENCY_BLOCK - 1u)
                                & (NZX_RECENCY_BLOCK - 1u);
            uint16_t *p = w->order + j * NZX_RECENCY_BLOCK + last;
            const uint16_t next = *p;
            *p = carry;
            w->heads[j] = (uint8_t)last;
            carry = next;
        }
        uint16_t *p = w->order + b * NZX_RECENCY_BLOCK;
        const unsigned head = w->heads[b];
        if (k == NZX_RECENCY_BLOCK - 1u) {
            const unsigned last = (head + k) & (NZX_RECENCY_BLOCK - 1u);
            p[last] = carry;
            w->heads[b] = (uint8_t)last;
        } else {
            /* The prefix is one or two physically contiguous spans.
             * For a wrap, copy the low span before replacing p[0]. */
            if (head + k < NZX_RECENCY_BLOCK) {
                memmove(p + head + 1u, p + head, k * sizeof *p);
            } else {
                const unsigned low = head + k - NZX_RECENCY_BLOCK;
                memmove(p + 1u, p, low * sizeof *p);
                p[0] = p[NZX_RECENCY_BLOCK - 1u];
                memmove(p + head + 1u, p + head,
                        (NZX_RECENCY_BLOCK - 1u - head) * sizeof *p);
            }
            p[head] = carry;
        }
        return selected;
    }
#endif

#if NZX_RECENCY_SMALL
    if (code <= NZX_RECENCY_SMALL) {
        /* Same logical move as memmove(order+1, order, code*2).
         * Stores run from high indexes to low, preserving source values. */
        switch (code) {
#if NZX_RECENCY_SMALL == 16
            case 16: w->order[16] = w->order[15]; /* fall through */
            case 15: w->order[15] = w->order[14]; /* fall through */
            case 14: w->order[14] = w->order[13]; /* fall through */
            case 13: w->order[13] = w->order[12]; /* fall through */
            case 12: w->order[12] = w->order[11]; /* fall through */
            case 11: w->order[11] = w->order[10]; /* fall through */
            case 10: w->order[10] = w->order[9]; /* fall through */
            case  9: w->order[9] = w->order[8]; /* fall through */
#endif
            case  8: w->order[8] = w->order[7]; /* fall through */
            case  7: w->order[7] = w->order[6]; /* fall through */
            case  6: w->order[6] = w->order[5]; /* fall through */
            case  5: w->order[5] = w->order[4]; /* fall through */
            case  4: w->order[4] = w->order[3]; /* fall through */
            case  3: w->order[3] = w->order[2]; /* fall through */
            case  2: w->order[2] = w->order[1]; /* fall through */
            case  1: w->order[1] = w->order[0]; break;
            default: break;
        }
        w->order[0] = (uint16_t)selected;
        return selected;
    }
#endif
    memmove(w->order + 1, w->order, code * sizeof(uint16_t));
    w->order[0] = (uint16_t)selected;
    return selected;
}
#endif
