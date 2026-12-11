# Product plan

Start with GameDev and netcode. The primary use case is packing state snapshots with known integer bounds in C, C++, and WASM, using caller-provided buffers. Embedded telemetry is a second example that exercises small packets and fixed memory. Keep research history and experimental A0/A2 and NZR1 contracts in technical references.

## Order of work

1. Complete the compression and throughput work first. Use Genesis and held-out SDO NAS0 corpora, zero-allocation decoding, and the same output bytes for every comparator. Keep plain and windowed profiles separate. Qualify against Zstd-3 with checksum on both size and checked decode time, and retain Zstd-19, trained dictionaries and LZ4 HC as stronger size baselines. Show active workspace, caller buffers, stack, and heap separately. Preserve cases where the alternatives win.
2. Build a five-minute path for new users. Generate a single-file C99/C++ header with a one-translation-unit implementation option. Verify that generated artifacts build and link in C and C++. Provide a game snapshot and an ESP32/STM32-style temperature/pressure example, including bounds checks and practical error handling. Provide a WASM/browser example using the same snapshot bytes.
3. Put a short RU/EN quickstart, measured results, and linking instructions at the top of the README. Prepare a Conan recipe, vcpkg port, Rust crate and npm/WASM package. Test packaging locally or in CI. Coordinate ownership and authentication before registry publication.
4. Freeze the v1 contract after interoperability, fuzzing, cross-platform and compatibility checks. Decide how the discriminator/version byte relates to schema identifiers, counts, checksums and lengths. Document when those fields are supplied externally and count any such metadata in self-contained results. Reserve undefined modes, reject unknown versions, define canonical encoding and publish golden vectors. Build and verify signed v1.0.0 release assets with checksums, binaries and the single header.
5. Prepare Show HN, Reddit and Habr material once the release exists. Include the reproducible commands, benchmarks on both architectures and losing cases. Gather feedback on decoding latency, schema ergonomics and integration.

## Flagship benchmark

Use snapshots of 64 players and 1,000 entities, plus smaller independent packets and a stream of snapshots with realistic change patterns. Include both deterministic synthetic distributions and a recorded workload with documented provenance. Use one command such as `./benchmarks/run_all.sh` to print the generated Markdown table.

| Field | Cardinality | Independent fixed width |
|---|---:|---:|
| Entity type | 16 | 4 |
| State flags | 8 | 3 |
| Team | 4 | 2 |
| Health | 101 | 7 |
| Ammo | 31 | 5 |
| Action rank | 21 | 5 |

The six-field schema contains 33,664,512 states, slightly more than 2^25. Independent bitpacking and one complete-record mixed-radix rank both take 26 bits, or 3,250 bytes for 1,000 records. A single joint rank for 1,000 records has a theoretical minimum of 25,005 bits, or 3,126 byte-aligned payload bytes. That minimum is for a uniform admissible set, excludes metadata and requires an implementation that ranks records jointly. It is not a measured package size.

Compare raw C layout with actual sizeof, tuned checked bitpacking, Protobuf via nanopb, FlatBuffers, Zstd level 1 and 3, and NiCE scalar, AVX2 and NEON. Report encoded wire bytes, encode/decode ns per record and per packet, allocations in steady-state and setup, peak workspace and output bytes. Match source and materialized output types, validation and checksum semantics, and report framing and dictionaries. Both raw memcpy and zero-copy access can be useful separate rows when their API contracts differ. Pin versions and publish CPU, compiler, flags, cache sizes and method. Promote measured results only.
