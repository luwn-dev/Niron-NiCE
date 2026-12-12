/* SPDX-License-Identifier: Apache-2.0 */
#define _POSIX_C_SOURCE 200809L
#include "nzr_decode.h"
#ifdef NZX_EXPERIMENT
#define BENCH_CODEC "NZX1"
#define decode_frame nzx_decode
typedef nzx_workspace bench_workspace;
#else
#define BENCH_CODEC "NZR1"
#define decode_frame nzr_decode
typedef nzr_workspace bench_workspace;
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <zstd.h>

#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "check failed at line %d\n", __LINE__); exit(1); } } while (0)

enum { CAPACITY = 1 << 20, SAMPLES = 11, REPEATS = 64 };
static uint8_t input[CAPACITY], frame[CAPACITY], output[CAPACITY], zstd[CAPACITY];
static bench_workspace workspace;
static volatile unsigned sink;

static size_t read_file(const char *path, uint8_t *buffer) {
    FILE *file = fopen(path, "rb");
    CHECK(file);
    const size_t size = fread(buffer, 1, CAPACITY, file);
    CHECK(!ferror(file) && fgetc(file) == EOF && fclose(file) == 0);
    return size;
}

static double now(void) {
    struct timespec time;
    CHECK(clock_gettime(CLOCK_MONOTONIC, &time) == 0);
    return (double)time.tv_sec * 1e9 + time.tv_nsec;
}

#ifdef NZR_PROFILE_STAGES
static double previous, totals[5];
void nzr_mark(unsigned stage) {
    double stamp = now();
    if (stage) totals[stage - 1] += stamp - previous;
    previous = stamp;
}
#endif

static int compare(const void *p, const void *q) {
    const double a = *(const double *)p, b = *(const double *)q;
    return (a > b) - (a < b);
}

int main(int argc, char **argv) {
    CHECK(argc == 3);
    const size_t plain = read_file(argv[1], input), coded = read_file(argv[2], frame);
    CHECK(plain && coded);
    CHECK(!decode_frame(&workspace, frame, coded, output, plain));
    CHECK(!memcmp(input, output, plain));
    for (size_t i = 0; i < coded; ++i) {
        frame[i] ^= 0x80;
        CHECK(decode_frame(&workspace, frame, coded, output, plain));
        frame[i] ^= 0x80;
        CHECK(decode_frame(&workspace, frame, i, output, plain));
    }

    ZSTD_CCtx *encoder = ZSTD_createCCtx();
    ZSTD_DCtx *decoder = ZSTD_createDCtx();
    CHECK(encoder && decoder);
    CHECK(!ZSTD_isError(ZSTD_CCtx_setParameter(encoder, ZSTD_c_checksumFlag, 1)));
#ifdef NZX_EXPERIMENT
    const int levels[] = {1, 9, 19};
    for (unsigned i = 0; i < sizeof levels / sizeof levels[0]; ++i) {
        CHECK(!ZSTD_isError(ZSTD_CCtx_setParameter(encoder, ZSTD_c_compressionLevel, levels[i])));
        size_t bytes = ZSTD_compress2(encoder, zstd, CAPACITY, input, plain);
        CHECK(!ZSTD_isError(bytes));
        CHECK(ZSTD_decompress(output, plain, zstd, bytes) == plain);
        CHECK(!memcmp(input, output, plain));
        printf("Zstd level %d checksum bytes %zu\n", levels[i], bytes);
    }
    CHECK(!ZSTD_isError(ZSTD_CCtx_reset(encoder, ZSTD_reset_session_and_parameters)));
    CHECK(!ZSTD_isError(ZSTD_CCtx_setParameter(encoder, ZSTD_c_checksumFlag, 1)));
#endif
    CHECK(!ZSTD_isError(ZSTD_CCtx_setParameter(encoder, ZSTD_c_compressionLevel, 3)));
    const size_t other = ZSTD_compress2(encoder, zstd, CAPACITY, input, plain);
    CHECK(!ZSTD_isError(other));
#ifdef NZR_PROFILE_STAGES
    memset(totals, 0, sizeof totals);
#endif
    double time[2][SAMPLES];
    for (unsigned sample = 0; sample < SAMPLES; ++sample) {
        for (unsigned i = 0; i < 2; ++i) {
            unsigned k = (sample + i) % 2;
            const double start = now();
            for (unsigned r = 0; r < REPEATS; ++r) {
                if (k) CHECK(ZSTD_decompressDCtx(decoder, output, plain, zstd, other) == plain);
                else CHECK(!decode_frame(&workspace, frame, coded, output, plain));
                sink += output[r % plain];
            }
            time[k][sample] = (now() - start) / REPEATS;
            CHECK(!memcmp(input, output, plain));
        }
    }
    printf("{\"codec\":\"" BENCH_CODEC "\",\"output_bytes\":%zu,\"wire_bytes\":%zu,\"zstd_bytes\":%zu,"
           "\"zstd_version\":\"%s\",\"batch\":%d", plain, coded, other,
           ZSTD_versionString(), REPEATS);
    for (unsigned k = 0; k < 2; ++k) {
        printf(",\"%s_ns\":[", k ? "zstd" : "nzr");
        for (unsigned j = 0; j < SAMPLES; ++j)
            printf("%s%.2f", j ? "," : "", time[k][j]);
        printf("]");
    }
#ifdef NZR_PROFILE_STAGES
    printf(",\"stage_mean_ns\":[");
    for (unsigned j = 0; j < 5; ++j)
        printf("%s%.2f", j ? "," : "", totals[j] / (SAMPLES * REPEATS));
    printf("]");
#endif
    puts("}");
    for (unsigned k = 0; k < 2; ++k)
        qsort(time[k], SAMPLES, sizeof(double), compare);
    printf("Output %zu B, " BENCH_CODEC " %zu B %.2f us, Zstd-3 plus checksum %zu B %.2f us\n",
           plain, coded, time[0][SAMPLES / 2] / 1000, other, time[1][SAMPLES / 2] / 1000);
    printf(BENCH_CODEC " explicit workspace %zu B, Zstd reused context %zu B\n",
           sizeof(workspace), ZSTD_sizeof_DCtx(decoder));
    ZSTD_freeDCtx(decoder);
    ZSTD_freeCCtx(encoder);
    return 0;
}
