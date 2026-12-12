/* SPDX-License-Identifier: Apache-2.0
 * Included only by the experimental build of nzr_decode.c.
 * C(256,k) * C(4095,k-1) < 2^(256+12*255). Allow a 12-bit multiplier.
 * Active limbs avoid paying for this conservative bound on each iteration. */
enum { NZX_LIMBS = 104, NZX_HEADER = 20 };
typedef struct {
    uint32_t limb[NZX_LIMBS];
    unsigned used;
} Natural;

static void trim(Natural *x) {
    while (x->used && !x->limb[x->used-1]) --x->used;
}

/* Exact integer scaling, with small positive divisor. */
static int scale(Natural *x, unsigned multiplier, unsigned divisor) {
    uint64_t carry = 0;
    for (unsigned i = 0; i < x->used; ++i) {
        carry += (uint64_t)x->limb[i] * multiplier;
        x->limb[i] = (uint32_t)carry;
        carry >>= 32;
    }
    if (carry) {
        if (x->used == NZX_LIMBS) return 1;
        x->limb[x->used++] = (uint32_t)carry;
        carry = 0;
    }
    for (unsigned i = x->used; i; --i) {
        carry = (carry << 32) | x->limb[i-1];
        x->limb[i-1] = (uint32_t)(carry / divisor);
        carry %= divisor;
    }
    trim(x);
    return carry != 0;
}

static int less(const Natural *x, const Natural *y) {
    if (x->used != y->used) return x->used < y->used;
    for (unsigned i = x->used; i; --i)
        if (x->limb[i-1] != y->limb[i-1]) return x->limb[i-1] < y->limb[i-1];
    return 0;
}

/* Caller established x >= y. */
static void subtract(Natural *x, const Natural *y) {
    uint64_t borrow = 0;
    for (unsigned i = 0; i < x->used; ++i) {
        uint64_t v = (uint64_t)x->limb[i] - borrow - (i < y->used ? y->limb[i] : 0);
        x->limb[i] = (uint32_t)v;
        borrow = v >> 63;
    }
    trim(x);
}

/* Partition by presence of n-1. Retain the trailing class cardinality
 * as a common factor so no wide / wide division is necessary. */
static int subset(Natural *space, Natural *code, unsigned n, unsigned k, uint16_t *out) {
    while (k) {
        Natural low = *space;
        if (k > n || scale(&low, n-k, n)) return 1;
        if (less(code, &low)) {
            *space = low;
        } else {
            subtract(code, &low);
            subtract(space, &low);
            out[--k] = (uint16_t)(n-1);
        }
        --n;
    }
    return 0;
}

static int ranked(Stream *s, nzr_workspace *w, unsigned index,
                  const uint8_t *p, size_t size, size_t count) {
    if (size < 6 || !count) return 1;
    unsigned k = p[1] + 1u;
    Natural space = {{1}, 1}, code = {{0}, 0}, one = {{1}, 1};
    for (unsigned i = 1; i < k; ++i)
        if (scale(&space, 4096-i, i)) return 1;
    for (unsigned i = 1; i <= k; ++i)
        if (scale(&space, 257-i, i)) return 1;
    Natural top = space;
    subtract(&top, &one);
    unsigned bytes = 4 * (top.used - 1);
    for (uint32_t v = top.limb[top.used-1]; v; v >>= 8) ++bytes;
    if (size < 6 + bytes) return 1;
    code.used = (bytes + 3) / 4;
    for (unsigned i = 0; i < bytes; ++i)
        code.limb[i/4] |= (uint32_t)p[2+i] << (8 * (i%4));
    trim(&code);
    uint16_t symbols[256], ends[256];
    if (!less(&code, &space) || subset(&space, &code, 256, k, symbols) ||
        subset(&space, &code, 4095, k-1, ends) || code.used) return 1;

    /* Reuse the checked sparse initializer. The synthetic header contains
     * only model and initial state. Rebind the tail before returning. */
    uint8_t header[7 + 3*256] = {1, (uint8_t)k, (uint8_t)(k >> 8)};
    ends[k-1] = 4095;
    unsigned prev = 0;
    for (unsigned i = 0; i < k; ++i) {
        unsigned end = ends[i] + 1u, f = end - prev;
        header[3+3*i] = (uint8_t)symbols[i];
        header[4+3*i] = (uint8_t)f;
        header[5+3*i] = (uint8_t)(f >> 8);
        prev = end;
    }
    memcpy(header + 3 + 3*k, p + 2 + bytes, 4);
    if (init(s, w, index, header, 7 + 3*k, count)) return 1;
    s->next = p + 6 + bytes;
    s->end = p + size;
    return k == 1 && s->next != s->end;
}

typedef struct {
    const uint8_t *next, *end;
    unsigned acc, used;
} BitInput;

static int read_bits(BitInput *b, unsigned width, unsigned *out) {
    while (b->used < width) {
        if (b->next == b->end) return 1;
        b->acc |= (unsigned)*b->next++ << b->used;
        b->used += 8;
    }
    *out = b->acc & ((1u << width) - 1);
    b->used -= width;
    b->acc >>= width;
    return 0;
}

static int read_positive(BitInput *b, unsigned mode, unsigned *out) {
    unsigned q = 0, bit, suffix;
    for (;;) {
        if (read_bits(b, 1, &bit)) return 1;
        if (bit) break;
        if (++q > (mode == 12 ? 12u : (4095u >> mode))) return 1;
    }
    if (read_bits(b, mode == 12 ? q : mode, &suffix)) return 1;
    *out = (mode == 12 ? 1u << q : 1u + (q << mode)) + suffix;
    return 0;
}

static int fast_model(Stream *s, nzr_workspace *w, unsigned index,
                      const uint8_t *p, size_t size, size_t count) {
    if (size < 7 || !count) return 1;
    unsigned k = p[1]+1u, kind = p[2] >> 4, mode = p[2] & 15;
    if (kind > 3 || mode > 12) return 1;
    BitInput b = {p+3, p+size-4, 0, 0};
    uint8_t header[7+3*256] = {1, (uint8_t)k, (uint8_t)(k >> 8)};
    if (kind == 0 || kind == 2) {
        unsigned end = 0;
        for (unsigned i = 0; i < k; ++i) {
            unsigned gap = 1;
            if (kind == 2 && read_positive(&b, 12, &gap)) return 1;
            if (gap > 256-end) return 1;
            end += gap;
            header[3+3*i] = (uint8_t)(end-1);
        }
    } else {
        unsigned n = 0;
        uint8_t missing[256] = {0};
        if (kind == 3) {
            for (unsigned i = k; i < 256; ++i) {
                unsigned v;
                if (read_bits(&b, 8, &v) || missing[v]) return 1;
                missing[v] = 1;
            }
        }
        for (unsigned i = 0; i < 256; ++i) {
            unsigned present = !missing[i];
            if (kind == 1 && read_bits(&b, 1, &present)) return 1;
            if (present) header[3+3*n++] = (uint8_t)i;
        }
        if (n != k) return 1;
    }
    unsigned remaining = 4096;
    for (unsigned i = 0; i < k; ++i) {
        unsigned f = remaining;
        if (i+1 < k && (read_positive(&b, mode, &f) || f >= remaining)) return 1;
        header[4+3*i] = (uint8_t)f;
        header[5+3*i] = (uint8_t)(f >> 8);
        remaining -= f;
    }
    if (b.acc) return 1;
    memcpy(header+3+3*k, b.next, 4);
    if (init(s, w, index, header, 7+3*k, count)) return 1;
    s->next = b.next+4;
    s->end = p+size;
    return k == 1 && s->next != s->end;
}

int nzx_decode(nzx_workspace *w, const uint8_t *frame, size_t size,
               uint8_t *out, size_t output_size) {
    static const unsigned windows[] = {0, 16, 64, 256, 1024, 4096};
    if (!w || !frame || (!out && output_size) || size < NZX_HEADER + 4 ||
        memcmp(frame, "NZX1", 4) || frame[5] >= 6 ||
        le(frame + 6, 2) * 2u != output_size ||
        crc32_bytes(frame, size-4) != le(frame + size-4, 4)) return 1;
    unsigned split = frame[4], window = windows[frame[5]];
    unsigned shapes = le(frame+8, 2), matches = le(frame+10, 2);
    if ((split && (split < 4 || split > 8)) || shapes > output_size/2 ||
        matches > shapes) return 1;
    unsigned counts[] = {shapes, matches, matches, shapes-matches, shapes-matches};
    Stream streams[5];
    size_t pos = NZX_HEADER;
    const uint8_t *tail = NULL, *end = NULL;
    for (unsigned i = 0; i < 5; ++i) {
        size_t length = i == 4 ? size-4-pos : le(frame+12+2*i, 2);
        if (length > size-4-pos) return 1;
        const uint8_t *p = frame + pos;
        if (!split && i == 2) {
            tail = p;
            end = p + length;
        } else {
            if (!length) return 1;
            if ((p[0] == 3 ? ranked : p[0] == 4 ? fast_model : init)(&streams[i], &w->tables, i,
                                             p, length, counts[i])) return 1;
        }
        pos += length;
    }
    if (window)
        for (unsigned i = 0; i < 4096; ++i) w->order[i] = (uint16_t)i;
    unsigned acc = 0, used = 0;
    for (size_t done = 0; done < output_size;) {
        unsigned shape, high, low, code;
        if (pull(streams, &shape)) return 1;
        if (!shape) {
            if (pull(streams+3, &high) || high > 20 || pull(streams+4, &low)) return 1;
            out[done++] = (uint8_t)low;
            out[done++] = (uint8_t)high;
            continue;
        }
        if (pull(streams+1, &high)) return 1;
        if (split) {
            if (high >= (4096u >> split) || pull(streams+2, &low) ||
                low >= (1u << split)) return 1;
            code = (high << split) | low;
        } else if (high) {
            if (high > 12) return 1;
            unsigned width = high - 1;
            while (used < width) {
                if (tail == end) return 1;
                acc |= (unsigned)*tail++ << used;
                used += 8;
            }
            code = (1u << width) | (acc & ((1u << width)-1));
            acc >>= width;
            used -= width;
        } else code = 0;
        unsigned distance = code;
        if (window) {
            distance = w->order[code];
            if (code >= window) {
                w->order[code] = w->order[window-1];
                code = window-1;
            }
            memmove(w->order+1, w->order, code * sizeof(uint16_t));
            w->order[0] = (uint16_t)distance;
        }
        size_t bytes = 2u * (shape + 1u), back = 2u * (distance + 1u);
        if (back > done || bytes > output_size-done) return 1;
        copy_match(out+done, back, bytes);
        done += bytes;
    }
    for (unsigned i = 0; i < 5; ++i) {
        if (!split && i == 2) continue;
        if (streams[i].left || streams[i].next != streams[i].end ||
            streams[i].state != RANS_LOW) return 1;
    }
    return tail != end || acc != 0;
}
