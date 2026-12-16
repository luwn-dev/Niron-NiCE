/* SPDX-License-Identifier: Apache-2.0 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "spill.h"

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failure %d\n", __LINE__); exit(1); } } while (0)
static uint32_t input[SP_COUNT], output[SP_COUNT];
static uint8_t wire[SP_BYTES];
static volatile uint64_t sink;

static double now(void) {
    struct timespec t;
    CHECK(!clock_gettime(CLOCK_MONOTONIC, &t));
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static int compare(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

int main(void) {
    uint32_t state = 42;
    uint64_t expected = 0, sum = 0;
    for (unsigned i = 0; i < SP_COUNT; ++i) {
        state = state * 1664525u + 1013904223u;
        input[i] = (uint32_t)(state % SP_BASE);
        expected += input[i];
    }
    CHECK(!sp_encode(input, SP_COUNT, wire, SP_BYTES));
    enum { SAMPLES = 11, REPS = 2048, MODES = 5 };
    double times[MODES][SAMPLES];
    for (unsigned s = 0; s < SAMPLES; ++s) {
        for (unsigned j = 0; j < MODES; ++j) {
            unsigned k = (s + j) % MODES;
            double start = now();
            for (unsigned i = 0; i < REPS; ++i) {
                if (!k) {
                    CHECK(!sp_encode(input, SP_COUNT, wire, SP_BYTES));
                    sink += wire[i % SP_BYTES];
                } else if (k == 1 || k == 2) {
                    CHECK((k == 1 ? sp_decode : sp_parallel)(wire, SP_BYTES, output, SP_COUNT) == 0);
                    sink += output[i % SP_COUNT];
                } else {
                    if (k == 3) {
                        CHECK(!sp_decode(wire, SP_BYTES, output, SP_COUNT));
                        sum = 0;
                        for (unsigned r = 0; r < SP_COUNT; ++r) sum += output[r];
                    } else CHECK(!sp_sum(wire, SP_BYTES, &sum));
                    sink += sum;
                }
            }
            times[k][s] = (now() - start) / (REPS * SP_COUNT);
            if (k == 1 || k == 2) CHECK(!memcmp(output, input, sizeof input));
            if (k >= 3) CHECK(sum == expected);
        }
    }
    printf("bits=%u encode/decode/interleaved/decode+sum/fused ns per digit", SP_BITS);
    for (unsigned k = 0; k < MODES; ++k) {
        qsort(times[k], SAMPLES, sizeof(double), compare);
        printf(" %.3f", times[k][SAMPLES / 2]);
    }
    puts("");
}
