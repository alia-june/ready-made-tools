# Native size descriptor

C11 header-only utility. `sd_describe(size, dst, capacity)` formats a caller-asserted size as a JSON descriptor without a source pointer. A temporary buffer prevents partial destination writes on reported failure. Requires a valid writable span for successful output. No source content, pointer address, allocation, or verification of claimed size. The test oracle uses snprintf; no independent libc certification or platform parity.

Compile and run `cc -std=c11 -Wall -Wextra -Werror -pedantic test_size_descriptor.c -o test_size_descriptor` then `./test_size_descriptor` (four sizes across 257 capacities, plus null rejection).
