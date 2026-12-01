# Native byte copy

C11 header-only utility. `bc_copy(dst, capacity, src, count)` uses memmove with overlap support; zero count succeeds even with null pointers. Nonzero null pointers or insufficient capacity reject before writing. No metadata output pointer, policy, recovery, allocation or structural copying.

Caller guarantees valid live stable spans and truthful capacity; invalid non-null pointers and concurrent access cannot be detected. No security isolation. The test oracle uses memmove, so tests wrapper behavior, not independent libc correctness.

Compile and run `cc -std=c11 -Wall -Wextra -Werror -pedantic test_byte_copy.c -o test_byte_copy` then `./test_byte_copy` (10,000 seeded cases).
