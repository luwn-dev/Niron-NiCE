/* SPDX-License-Identifier: Apache-2.0 */
#define _POSIX_C_SOURCE 200809L
#include "niron_nice.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define CHECK(condition) do { if (!(condition)) { \
    fprintf(stderr, "check failed at line %d\n", __LINE__); exit(1); } } while (0)

enum { first_chunk = 2 * NIRON_NICE_MAX_RECORDS, samples = 15, repeats = 192 };
static uint8_t input[2 * first_chunk], output[2 * first_chunk];
static uint8_t frames[2 * first_chunk + 18];
static volatile unsigned sink;

int baseline_decode(const uint8_t *, size_t, uint8_t *, size_t, size_t *);
typedef int (*decoder)(const uint8_t *, size_t, uint8_t *, size_t, size_t *);

static double now(void) {
    struct timespec time;
    CHECK(clock_gettime(CLOCK_MONOTONIC, &time) == 0);
    return (double)time.tv_sec * 1e9 + time.tv_nsec;
}

static int compare(const void *p, const void *q) {
    const double a = *(const double *)p, b = *(const double *)q;
    return (a > b) - (a < b);
}

int main(void) {
    const decoder decode[] = {baseline_decode, niron_nice_decode};
    size_t input_size = fread(input, 1, sizeof input, stdin), length[2];
    CHECK(input_size > first_chunk && !ferror(stdin) && fgetc(stdin) == EOF);
    CHECK(niron_nice_encode(input, first_chunk, NIRON_NICE_ALL,
                           frames, sizeof frames, &length[0]) == 0);
    CHECK(niron_nice_encode(input + first_chunk, input_size - first_chunk, NIRON_NICE_ALL,
                           frames + length[0], sizeof frames - length[0], &length[1]) == 0);
    double times[2][samples];
    for (unsigned s = 0; s < samples; ++s) {
        for (unsigned j = 0; j < 2; ++j) {
            unsigned k = (s + j) % 2;
            double start = now();
            for (unsigned r = 0; r < repeats; ++r) {
                size_t head = 0, tail = 0;
                CHECK(decode[k](frames, length[0], output, sizeof output, &head) == 0);
                CHECK(head == first_chunk);
                CHECK(decode[k](frames + length[0], length[1], output + head,
                                sizeof output - head, &tail) == 0);
                CHECK(head + tail == input_size);
                sink += output[r];
            }
            times[k][s] = (now() - start) / repeats / 1000;
            CHECK(memcmp(input, output, input_size) == 0);
        }
    }

    for (unsigned k = 0; k < 2; ++k)
        qsort(times[k], samples, sizeof(double), compare);
    printf("%zu bytes, baseline %.2f us, current %.2f us\n",
           length[0] + length[1], times[0][samples / 2], times[1][samples / 2]);
    return 0;
}
