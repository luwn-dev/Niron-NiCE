/* SPDX-License-Identifier: Apache-2.0 */
#include "niron_nice.h"

#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

#define RECORD_BYTES (2u * NIRON_NICE_MAX_RECORDS)
#define FRAME_BYTES (9u + RECORD_BYTES + (NIRON_NICE_MAX_RECORDS + 7u) / 8u)

static const uint8_t magic[] = {'N', 'I', 'R', 'O', 'N', 'N', 'C', 1};
static uint8_t records[RECORD_BYTES];
static uint8_t frame[FRAME_BYTES];
static uint32_t crc_table[256];

enum { EXIT_USAGE = 1, EXIT_DATA = 2, EXIT_IO = 3 };

static int fail(int status, const char *message) {
    fprintf(stderr, "niron-nice: %s\n", message);
    return status;
}

static int read_failure(const char *message) {
    if (ferror(stdin)) return fail(EXIT_IO, "input read failed");
    return fail(EXIT_DATA, message);
}

static int write_bytes(const uint8_t *bytes, size_t count) {
    return fwrite(bytes, 1, count, stdout) == count;
}

static void init_crc(void) {
    for (unsigned i = 0; i < 256; ++i) {
        uint32_t crc = i;
        for (unsigned bit = 0; bit < 8; ++bit) {
            uint32_t mask = UINT32_C(0) - (crc & 1u);
            crc = (crc >> 1) ^ (UINT32_C(0xedb88320) & mask);
        }
        crc_table[i] = crc;
    }
}

static uint32_t checksum(const uint8_t *bytes, size_t count) {
    uint32_t crc = UINT32_MAX;
    for (size_t i = 0; i < count; ++i)
        crc = (crc >> 8) ^ crc_table[(crc ^ bytes[i]) & 255u];
    return crc ^ UINT32_MAX;
}

static int pack(void) {
    if (!write_bytes(magic, sizeof magic)) return fail(EXIT_IO, "output write failed");
    for (;;) {
        size_t count = fread(records, 1, sizeof records, stdin);
        if (ferror(stdin)) return fail(EXIT_IO, "input read failed");
        if (!count) break;

        size_t length = 0;
        int rc = niron_nice_encode(records, count, NIRON_NICE_ALL,
                                   frame, sizeof frame, &length);
        if (rc) return fail(EXIT_DATA, "expected complete [value, rank 0..20] pairs");
        if (length > UINT16_MAX) return fail(EXIT_DATA, "frame too large");

        uint32_t crc = checksum(frame, length);
        uint8_t header[] = {(uint8_t)length, (uint8_t)(length >> 8),
                            (uint8_t)crc, (uint8_t)(crc >> 8),
                            (uint8_t)(crc >> 16), (uint8_t)(crc >> 24)};
        if (!write_bytes(header, sizeof header) || !write_bytes(frame, length))
            return fail(EXIT_IO, "output write failed");
    }

    const uint8_t end[2] = {0, 0};
    if (!write_bytes(end, sizeof end)) return fail(EXIT_IO, "output write failed");
    return 0;
}

static int unpack(int verify_only) {
    uint8_t header[sizeof magic];
    if (fread(header, 1, sizeof magic, stdin) != sizeof magic)
        return read_failure("missing or truncated stream header");
    if (memcmp(header, magic, sizeof magic))
        return fail(EXIT_DATA, "unrecognized stream signature or version");

    for (;;) {
        if (fread(header, 1, 2, stdin) != 2)
            return read_failure("missing or truncated frame length");
        size_t length = (size_t)header[0] | ((size_t)header[1] << 8);
        if (!length) break;
        if (length < 9 || length > sizeof frame)
            return fail(EXIT_DATA, "frame length out of range");
        if (fread(header, 1, 4, stdin) != 4 ||
            fread(frame, 1, length, stdin) != length)
            return read_failure("truncated frame");

        uint32_t crc = (uint32_t)header[0] | ((uint32_t)header[1] << 8) |
                       ((uint32_t)header[2] << 16) | ((uint32_t)header[3] << 24);
        if (checksum(frame, length) != crc) return fail(EXIT_DATA, "frame checksum mismatch");

        size_t count = 0;
        int rc = verify_only
            ? niron_nice_validate(frame, length, &count)
            : niron_nice_decode(frame, length, records, sizeof records, &count);
        if (rc || !count) return fail(EXIT_DATA, "invalid or empty record frame");
        if (!verify_only && !write_bytes(records, count))
            return fail(EXIT_IO, "output write failed");
    }
    if (fgetc(stdin) != EOF) return fail(EXIT_DATA, "trailing bytes after end marker");
    if (ferror(stdin)) return fail(EXIT_IO, "input read failed");
    return 0;
}

static void usage(FILE *stream) {
    fputs("Usage: niron-nice pack|unpack|verify < input [> output]\n"
          "pack reads [value, rank 0..20] byte pairs; unpack restores them.\n",
          stream);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--help")) {
        usage(stdout);
        return fflush(stdout) == EOF ? EXIT_IO : 0;
    }
    if (argc != 2 || (strcmp(argv[1], "pack") && strcmp(argv[1], "unpack") &&
                      strcmp(argv[1], "verify"))) {
        usage(stderr);
        return EXIT_USAGE;
    }

    int encoding = !strcmp(argv[1], "pack");
    int verify_only = !strcmp(argv[1], "verify");
#ifdef _WIN32
    if (_setmode(_fileno(stdin), _O_BINARY) < 0 ||
        (!verify_only && _setmode(_fileno(stdout), _O_BINARY) < 0))
        return fail(EXIT_IO, "cannot set binary stream mode");
#endif
    init_crc();
    int status = encoding ? pack() : unpack(verify_only);
    if (!status && !verify_only && fflush(stdout) == EOF)
        return fail(EXIT_IO, "output write failed");
    return status;
}
