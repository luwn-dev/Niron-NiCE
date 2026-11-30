#!/bin/sh
set -eu
mkdir -p build-wasm
clang --target=wasm32 -Os -ffreestanding -fno-builtin -nostdlib -Iinclude src/niron_nice.c \
  -Wl,--no-entry -Wl,--export-memory -Wl,--export=__heap_base \
  -Wl,--export=niron_nice_bound -Wl,--export=niron_nice_plan \
  -Wl,--export=niron_nice_encode -Wl,--export=niron_nice_validate \
  -Wl,--export=niron_nice_decode -Wl,--strip-all -o build-wasm/niron_nice.wasm

# Separate profile: applications needing only A0/A2 need not load MR64.
clang --target=wasm32 -Os -ffreestanding -fno-builtin -nostdlib -Iinclude src/niron_nice_exact.c \
  -Wl,--no-entry -Wl,--export-memory -Wl,--export=__heap_base \
  -Wl,--export=niron_nice_mr64_init -Wl,--export=niron_nice_mr64_rank \
  -Wl,--export=niron_nice_mr64_unrank -Wl,--export=niron_nice_mr64_encode \
  -Wl,--export=niron_nice_mr64_decode -Wl,--export=niron_nice_sparse8_width \
  -Wl,--export=niron_nice_sparse8_rank -Wl,--export=niron_nice_sparse8_unrank \
  -Wl,--strip-all -o build-wasm/niron_nice_exact.wasm
