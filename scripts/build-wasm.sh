#!/bin/sh
set -eu
mkdir -p build-wasm
clang --target=wasm32 -Os -ffreestanding -fno-builtin -nostdlib -Iinclude src/niron_nice.c \
  -Wl,--no-entry -Wl,--export-memory -Wl,--export=__heap_base \
  -Wl,--export=niron_nice_bound -Wl,--export=niron_nice_plan \
  -Wl,--export=niron_nice_encode -Wl,--export=niron_nice_validate \
  -Wl,--export=niron_nice_decode -Wl,--strip-all -o build-wasm/niron_nice.wasm
