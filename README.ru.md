# Niron-NiCE

**Niron Cardinality Encoding — кодирование структурированных записей без динамических аллокаций.**

[English](README.md) · [Apache-2.0](LICENSE)

Экспериментальная переносимая C99-библиотека для пар «байт значения, категория 0–20». Совместима с экспериментальным форматом Genesis A0/A2, не универсальный архиватор. Поддержаны Raw8, Dense16, Prefix, Mask M8, B5/64 и адаптивный выбор глобального формата или блоков по 256 записей. Буферы принадлежат вызывающей стороне, нет malloc, внешних вызовов или дополнительных guard bytes. Декодер проверяет весь кадр до записи. Лимит 21845 записей унаследован от Genesis. Каноничность не заменяет контроль целостности и аутентификацию.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Можно включить src/niron_nice.c непосредственно в C99-проект. WASM: `sh scripts/build-wasm.sh`, тест: `node tests/test_wasm.mjs`.

[API](include/niron_nice.h) · [Формат](docs/FORMAT.md) · [План](docs/ROADMAP.md) · [Эталонные реализации](reference/genesis/README.md).

B5 использует обратный множитель с точной коррекцией. Обобщённое смешанное основание, SIMD, генератор схем и версионированный публичный контейнер — следующие этапы. Имя пакета-кандидата niron-nice, префикс C API niron_nice_. Расширение .nice предварительное; не заявляется регистрация товарного знака или MIME-типа.
