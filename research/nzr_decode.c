/* SPDX-License-Identifier: Apache-2.0 */
#include "nzr_decode.h"
#include <string.h>
#if defined(__aarch64__) && defined(__ARM_FEATURE_CRC32) && defined(NZR_ARM_CRC) && NZR_ARM_CRC
#include <arm_acle.h>
#define NZR_USE_ARM_CRC 1
#endif

#ifdef NZR_PROFILE_STAGES
extern void nzr_mark(unsigned stage);
#else
#define nzr_mark(stage) ((void)0)
#endif

enum { RANS_BITS = 12, RANS_LOW = 1 << 23, FRAME_HEADER = 11 + NZR_STREAMS * 8 };
typedef struct {
    const uint8_t *next, *end;
    const nzr_slot *slots;
#if NZR_COMPACT_TABLES
    const uint32_t *entries;
#endif
    uint32_t state;
    size_t left;
} Stream;

static uint32_t le(const uint8_t *src, unsigned width) {
    uint32_t value = 0;
    for (unsigned i = 0; i < width; ++i) value |= (uint32_t)src[i] << (8 * i);
    return value;
}

#if defined(__x86_64__) && defined(__PCLMUL__) && defined(NZR_PCLMUL) && NZR_PCLMUL
#include <wmmintrin.h>
#define NZR_USE_PCLMUL 1

static inline __m128i load_block(const uint8_t *p) {
    __m128i v;
    memcpy(&v, p, sizeof v);
    return v;
}

/* Reflected order. Multiplication of two reversed 64-bit polynomials
 * contributes one implicit x in the reversed 128-bit product. For a
 * stride of s bits, use reversed remainders of x^(s+63) and x^(s-1)
 * modulo x^32 + 0x04c11db7 in the low and high lanes respectively. */
static inline __m128i fold_block(__m128i a, __m128i b, __m128i factor) {
    __m128i first = _mm_clmulepi64_si128(a, factor, 0x00);
    __m128i last = _mm_clmulepi64_si128(a, factor, 0x11);
    return _mm_xor_si128(b, _mm_xor_si128(first, last));
}
#endif

static uint32_t crc32_bytes(const uint8_t *src, size_t size) {
#ifdef NZR_USE_ARM_CRC
    /* IEEE, not Castagnoli. Explicit LE input also handles unaligned frames. */
    uint32_t crc = UINT32_MAX;
    while (size >= 8) {
        uint64_t word = le(src, 4) | ((uint64_t)le(src + 4, 4) << 32);
        crc = __crc32d(crc, word);
        src += 8;
        size -= 8;
    }
    while (size) {
        crc = __crc32b(crc, *src++);
        --size;
    }
    return ~crc;
#else
    static const uint32_t table[256] = {
        0x00000000u, 0x77073096u, 0xee0e612cu, 0x990951bau, 0x076dc419u, 0x706af48fu, 0xe963a535u, 0x9e6495a3u,
        0x0edb8832u, 0x79dcb8a4u, 0xe0d5e91eu, 0x97d2d988u, 0x09b64c2bu, 0x7eb17cbdu, 0xe7b82d07u, 0x90bf1d91u,
        0x1db71064u, 0x6ab020f2u, 0xf3b97148u, 0x84be41deu, 0x1adad47du, 0x6ddde4ebu, 0xf4d4b551u, 0x83d385c7u,
        0x136c9856u, 0x646ba8c0u, 0xfd62f97au, 0x8a65c9ecu, 0x14015c4fu, 0x63066cd9u, 0xfa0f3d63u, 0x8d080df5u,
        0x3b6e20c8u, 0x4c69105eu, 0xd56041e4u, 0xa2677172u, 0x3c03e4d1u, 0x4b04d447u, 0xd20d85fdu, 0xa50ab56bu,
        0x35b5a8fau, 0x42b2986cu, 0xdbbbc9d6u, 0xacbcf940u, 0x32d86ce3u, 0x45df5c75u, 0xdcd60dcfu, 0xabd13d59u,
        0x26d930acu, 0x51de003au, 0xc8d75180u, 0xbfd06116u, 0x21b4f4b5u, 0x56b3c423u, 0xcfba9599u, 0xb8bda50fu,
        0x2802b89eu, 0x5f058808u, 0xc60cd9b2u, 0xb10be924u, 0x2f6f7c87u, 0x58684c11u, 0xc1611dabu, 0xb6662d3du,
        0x76dc4190u, 0x01db7106u, 0x98d220bcu, 0xefd5102au, 0x71b18589u, 0x06b6b51fu, 0x9fbfe4a5u, 0xe8b8d433u,
        0x7807c9a2u, 0x0f00f934u, 0x9609a88eu, 0xe10e9818u, 0x7f6a0dbbu, 0x086d3d2du, 0x91646c97u, 0xe6635c01u,
        0x6b6b51f4u, 0x1c6c6162u, 0x856530d8u, 0xf262004eu, 0x6c0695edu, 0x1b01a57bu, 0x8208f4c1u, 0xf50fc457u,
        0x65b0d9c6u, 0x12b7e950u, 0x8bbeb8eau, 0xfcb9887cu, 0x62dd1ddfu, 0x15da2d49u, 0x8cd37cf3u, 0xfbd44c65u,
        0x4db26158u, 0x3ab551ceu, 0xa3bc0074u, 0xd4bb30e2u, 0x4adfa541u, 0x3dd895d7u, 0xa4d1c46du, 0xd3d6f4fbu,
        0x4369e96au, 0x346ed9fcu, 0xad678846u, 0xda60b8d0u, 0x44042d73u, 0x33031de5u, 0xaa0a4c5fu, 0xdd0d7cc9u,
        0x5005713cu, 0x270241aau, 0xbe0b1010u, 0xc90c2086u, 0x5768b525u, 0x206f85b3u, 0xb966d409u, 0xce61e49fu,
        0x5edef90eu, 0x29d9c998u, 0xb0d09822u, 0xc7d7a8b4u, 0x59b33d17u, 0x2eb40d81u, 0xb7bd5c3bu, 0xc0ba6cadu,
        0xedb88320u, 0x9abfb3b6u, 0x03b6e20cu, 0x74b1d29au, 0xead54739u, 0x9dd277afu, 0x04db2615u, 0x73dc1683u,
        0xe3630b12u, 0x94643b84u, 0x0d6d6a3eu, 0x7a6a5aa8u, 0xe40ecf0bu, 0x9309ff9du, 0x0a00ae27u, 0x7d079eb1u,
        0xf00f9344u, 0x8708a3d2u, 0x1e01f268u, 0x6906c2feu, 0xf762575du, 0x806567cbu, 0x196c3671u, 0x6e6b06e7u,
        0xfed41b76u, 0x89d32be0u, 0x10da7a5au, 0x67dd4accu, 0xf9b9df6fu, 0x8ebeeff9u, 0x17b7be43u, 0x60b08ed5u,
        0xd6d6a3e8u, 0xa1d1937eu, 0x38d8c2c4u, 0x4fdff252u, 0xd1bb67f1u, 0xa6bc5767u, 0x3fb506ddu, 0x48b2364bu,
        0xd80d2bdau, 0xaf0a1b4cu, 0x36034af6u, 0x41047a60u, 0xdf60efc3u, 0xa867df55u, 0x316e8eefu, 0x4669be79u,
        0xcb61b38cu, 0xbc66831au, 0x256fd2a0u, 0x5268e236u, 0xcc0c7795u, 0xbb0b4703u, 0x220216b9u, 0x5505262fu,
        0xc5ba3bbeu, 0xb2bd0b28u, 0x2bb45a92u, 0x5cb36a04u, 0xc2d7ffa7u, 0xb5d0cf31u, 0x2cd99e8bu, 0x5bdeae1du,
        0x9b64c2b0u, 0xec63f226u, 0x756aa39cu, 0x026d930au, 0x9c0906a9u, 0xeb0e363fu, 0x72076785u, 0x05005713u,
        0x95bf4a82u, 0xe2b87a14u, 0x7bb12baeu, 0x0cb61b38u, 0x92d28e9bu, 0xe5d5be0du, 0x7cdcefb7u, 0x0bdbdf21u,
        0x86d3d2d4u, 0xf1d4e242u, 0x68ddb3f8u, 0x1fda836eu, 0x81be16cdu, 0xf6b9265bu, 0x6fb077e1u, 0x18b74777u,
        0x88085ae6u, 0xff0f6a70u, 0x66063bcau, 0x11010b5cu, 0x8f659effu, 0xf862ae69u, 0x616bffd3u, 0x166ccf45u,
        0xa00ae278u, 0xd70dd2eeu, 0x4e048354u, 0x3903b3c2u, 0xa7672661u, 0xd06016f7u, 0x4969474du, 0x3e6e77dbu,
        0xaed16a4au, 0xd9d65adcu, 0x40df0b66u, 0x37d83bf0u, 0xa9bcae53u, 0xdebb9ec5u, 0x47b2cf7fu, 0x30b5ffe9u,
        0xbdbdf21cu, 0xcabac28au, 0x53b39330u, 0x24b4a3a6u, 0xbad03605u, 0xcdd70693u, 0x54de5729u, 0x23d967bfu,
        0xb3667a2eu, 0xc4614ab8u, 0x5d681b02u, 0x2a6f2b94u, 0xb40bbe37u, 0xc30c8ea1u, 0x5a05df1bu, 0x2d02ef8du
    };
    uint32_t crc = UINT32_MAX;
    size_t i = 0;
#ifdef NZR_USE_PCLMUL
    if (size >= 64) {
        const __m128i one = _mm_set_epi64x((int64_t)UINT64_C(0x9ba54c6f00000000),
                                           INT64_C(0x65673b4600000000));
        const __m128i four = _mm_set_epi64x((int64_t)UINT64_C(0xcad38e8f00000000),
                                            INT64_C(0x653d982200000000));
        __m128i a = _mm_xor_si128(load_block(src), _mm_cvtsi32_si128(-1));
        __m128i b = load_block(src+16), c = load_block(src+32), d = load_block(src+48);
        for (i = 64; size-i >= 64; i += 64) {
            a = fold_block(a, load_block(src+i), four);
            b = fold_block(b, load_block(src+i+16), four);
            c = fold_block(c, load_block(src+i+32), four);
            d = fold_block(d, load_block(src+i+48), four);
        }
        a = fold_block(fold_block(fold_block(a, b, one), c, one), d, one);
        for (; size-i >= 16; i += 16) a = fold_block(a, load_block(src+i), one);
        uint8_t tail[16];
        memcpy(tail, &a, sizeof tail);
        crc = 0;
        for (unsigned j = 0; j < sizeof tail; ++j)
            crc = (crc >> 8) ^ table[(crc ^ tail[j]) & 255u];
    }
#endif
#if NZR_CRC_SLICE4
#include "nzr_crc_slice4.inc"
    for (; size - i >= 4; i += 4) {
        crc ^= le(src + i, 4);
        crc = slices[2][crc & 255u] ^ slices[1][(crc >> 8) & 255u]
            ^ slices[0][(crc >> 16) & 255u] ^ table[crc >> 24];
    }
#endif
    for (; i < size; ++i)
        crc = (crc >> 8) ^ table[(crc ^ src[i]) & 255u];
    return ~crc;
#endif
}

static int init(Stream *stream, nzr_workspace *workspace, unsigned index,
                const uint8_t *data, size_t size, size_t count) {
    nzr_slot *slots = workspace->slots[index];
#if NZR_COMPACT_TABLES
    uint32_t *entry_table = workspace->entries[index];
    stream->entries = entry_table;
#endif
    if (!size) return 1;
    stream->end = data + size;
    stream->left = count;
    if (data[0] == 0) {
        if (size - 1 != count) return 1;
        stream->next = data + 1;
        stream->slots = NULL;
        stream->state = RANS_LOW;
        return 0;
    }
    if (!count) return 1;
    unsigned start = 0, entries = 0;
    const uint8_t *row;
    if (data[0] == 1) {
        if (size < 7) return 1;
        entries = le(data + 1, 2);
        if (!entries || entries > 256 || entries * 3u > size - 7) return 1;
        row = data + 3;
    } else if (data[0] == 2) {
        /* Bitmap support + canonical base-128 weights, last weight implied.
         * Reserve four state bytes before reading any weight. */
        if (size < 37) return 1;
        for (unsigned s = 1; s <= 32; ++s) {
            unsigned bits = data[s];
            bits -= (bits >> 1) & 0x55u;
            bits = (bits & 0x33u) + ((bits >> 2) & 0x33u);
            entries += (bits + (bits >> 4)) & 15u;
        }
        if (!entries) return 1;
        row = data + 33;
    } else return 1;

    int previous = -1;
    unsigned symbol = 0;
    for (unsigned i = 0; i < entries; ++i) {
        unsigned f;
        if (data[0] == 1) {
            symbol = row[0];
            f = le(row + 1, 2);
            row += 3;
        } else {
            while (symbol < 256 &&
                   !(data[1 + (symbol >> 3)] & (1u << (symbol & 7)))) ++symbol;
            if (symbol == 256) return 1;
            if (i + 1 == entries) f = NZR_SLOTS - start;
            else {
                if ((size_t)(stream->end - row) <= 4) return 1;
                f = *row++;
                if (f & 128u) {
                    if ((size_t)(stream->end - row) <= 4) return 1;
                    unsigned upper = *row++;
                    if (!upper || upper > 31) return 1;
                    f = (f & 127u) | (upper << 7);
                }
            }
        }
        if ((int)symbol <= previous || !f || f > NZR_SLOTS - start) return 1;
#if NZR_INTERVALS
        /* Store each symbol's lower bound, including gaps in the support. */
        for (int j = previous + 1; j <= (int)symbol; ++j) slots[j] = (uint16_t)start;
        previous = (int)symbol;
        start += f;
#else
        previous = (int)symbol;
        const uint32_t entry = ((uint32_t)symbol << 24) | ((f - 1u) << 12) | start;
        /* A full-frequency transition is the identity. Only slot zero
         * is reachable from RANS_LOW and no renormalization is possible. */
        if (entries == 1) {
            if (f != NZR_SLOTS || stream->end - row != 4 ||
                le(row, 4) != RANS_LOW) return 1;
#if NZR_COMPACT_TABLES
            entry_table[0] = entry;
            slots[0] = 0;
#else
            slots[0] = entry;
#endif
            start = NZR_SLOTS;
            break;
        }
#if NZR_COMPACT_TABLES
        entry_table[i] = entry;
        memset(slots + start, (int)i, f);
        start += f;
#else
        for (unsigned end = start + f; start < end; ++start) slots[start] = entry;
#endif
#endif
        ++symbol;
    }
#if NZR_INTERVALS
    for (int j = previous + 1; j < 256; ++j) slots[j] = NZR_SLOTS;
#endif
    if (start != NZR_SLOTS || (size_t)(stream->end - row) < 4) return 1;
    stream->state = le(row, 4);
    if (stream->state < RANS_LOW || stream->state >> 31) return 1;
    stream->next = row + 4;
    stream->slots = slots;
    return 0;
}

static int pull(Stream *stream, unsigned *out) {
    if (!stream->left) return 1;
    --stream->left;
    if (!stream->slots) {
        *out = *stream->next++;
        return 0;
    }
    const uint32_t slot = stream->state & (NZR_SLOTS - 1);
#if NZR_INTERVALS
    /* Last lower bound <= slot skips all zero-width intervals. */
    unsigned symbol = 0;
    for (unsigned step = 128; step; step >>= 1) {
        unsigned next = symbol | step;
        if (stream->slots[next] <= slot) symbol = next;
    }
    const uint32_t start = stream->slots[symbol];
    const uint32_t end = symbol == 255 ? NZR_SLOTS : stream->slots[symbol+1];
    const uint32_t entry = ((uint32_t)symbol << 24) | ((end-start-1) << 12) | start;
#elif NZR_COMPACT_TABLES
    const uint32_t entry = stream->entries[stream->slots[slot]];
#else
    const uint32_t entry = stream->slots[slot];
#endif
    const uint32_t frequency = ((entry >> RANS_BITS) & (NZR_SLOTS - 1)) + 1;
    stream->state = frequency * (stream->state >> RANS_BITS)
                  + slot - (entry & (NZR_SLOTS - 1));
#if NZR_BOUNDED_RENORM
    /* Before renormalization state >= (RANS_LOW >> RANS_BITS) = 2^11:
     * positive frequency and nonnegative slot offset. Two bytes suffice
     * to restore the invariant state >= 2^23. Check each byte independently. */
    if (stream->state < RANS_LOW) {
        if (stream->next == stream->end) return 1;
        stream->state = (stream->state << 8) | *stream->next++;
        if (stream->state < RANS_LOW) {
            if (stream->next == stream->end) return 1;
            stream->state = (stream->state << 8) | *stream->next++;
        }
    }
#else
    while (stream->state < RANS_LOW) {
        if (stream->next == stream->end) return 1;
        stream->state = (stream->state << 8) | *stream->next++;
    }
#endif
    *out = entry >> 24;
    return 0;
}

static void copy_match(uint8_t *out, size_t distance, size_t length) {
    size_t copied = distance < length ? distance : length;
    memcpy(out, out - distance, copied);
    while (copied < length) {
        const size_t count = copied < length - copied ? copied : length - copied;
        memcpy(out + copied, out, count);
        copied += count;
    }
}

int nzr_decode(nzr_workspace *workspace, const uint8_t *frame, size_t size,
               uint8_t *output, size_t output_size) {
    nzr_mark(0);
    if (!workspace || !frame || (!output && output_size) || size < FRAME_HEADER + 4
        || memcmp(frame, "NZR1", 4) || frame[4] != 8 || frame[5]
        || frame[10] != NZR_STREAMS || output_size % 2
        || output_size / 2 != le(frame + 6, 4)) return 1;
    nzr_mark(1);
    if (crc32_bytes(frame, size - 4) != le(frame + size - 4, 4)) return 1;

    nzr_mark(2);
    Stream streams[NZR_STREAMS];
    size_t pos = FRAME_HEADER;
    for (unsigned i = 0; i < NZR_STREAMS; ++i) {
        const uint8_t *header = frame + 11 + 8 * i;
        const size_t count = le(header, 4), length = le(header + 4, 4);
        if (count > output_size / 2 || length > size - 4 - pos
            || init(&streams[i], workspace, i, frame + pos, length, count)) return 1;
        pos += length;
    }
    if (pos != size - 4) return 1;

    nzr_mark(3);
    for (size_t done = 0; done < output_size;) {
        unsigned shape, high, low;
        if (pull(&streams[0], &shape)) return 1;
        if (!shape) {
            if (pull(&streams[3], &high) || high > 20 || pull(&streams[4], &low)) return 1;
            output[done++] = (uint8_t)low;
            output[done++] = (uint8_t)high;
        } else {
            if (pull(&streams[1], &high) || high > 15 || pull(&streams[2], &low)) return 1;
            const size_t distance = 2u * ((high << 8) + low + 1u);
            const size_t length = 2u * (shape + 1u);
            if (distance > done || length > output_size - done) return 1;
            copy_match(output + done, distance, length);
            done += length;
        }
    }

    nzr_mark(4);
    for (unsigned i = 0; i < NZR_STREAMS; ++i)
        if (streams[i].left || streams[i].next != streams[i].end ||
            streams[i].state != RANS_LOW) return 1;
    nzr_mark(5);
    return 0;
}

#ifdef NZX_EXPERIMENT
#include "nzx_decode.inc"
#endif
