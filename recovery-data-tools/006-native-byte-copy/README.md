# Native byte copy

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You own the source and destination memory and need to copy a known number of bytes, including when the regions overlap.

```text
valid source + valid destination -> capacity check -> byte copy
```

## Worked example

Save this as `example.c` in the component folder. Compile with `cc -std=c11 -Wall -Wextra -Werror -pedantic example.c -o example`, then run `./example`.

```c
#include <assert.h>
#include "byte_copy.h"

int main(void) {
    const unsigned char source[] = {10, 20, 30};
    unsigned char target[3] = {0};

    assert(bc_copy(target, sizeof target, source, sizeof source) == BC_OK);
    assert(target[0] == 10 && target[1] == 20 && target[2] == 30);
    return 0;
}
```

**Boundary:** A capacity check cannot tell whether a non-null pointer is valid. Pass only live, stable regions you are allowed to read or write.

If you need a size record without moving bytes, use [Native size descriptor](../007-native-descriptor/README.md).

## Detailed contract and verification

C11 header-only utility. `bc_copy(dst, capacity, src, count)` uses memmove with overlap support; zero count succeeds even with null pointers. Nonzero null pointers or insufficient capacity reject before writing. No metadata output pointer, policy, recovery, allocation or structural copying.

Caller guarantees valid live stable spans and truthful capacity; invalid non-null pointers and concurrent access cannot be detected. No security isolation. The test oracle uses memmove, so tests wrapper behavior, not independent libc correctness.

Compile and run `cc -std=c11 -Wall -Wextra -Werror -pedantic test_byte_copy.c -o test_byte_copy` then `./test_byte_copy` (10,000 seeded cases).
