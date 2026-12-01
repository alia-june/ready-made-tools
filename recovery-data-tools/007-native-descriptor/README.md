# Native size descriptor

[Back to Recovery Data Tools](../README.md)

**Standalone source preview.** Linux-tested package; not a production recovery runtime.

## Use it when

You want a small JSON record for a size you already have, without providing or reading a source buffer.

```text
caller-supplied size -> format JSON -> caller's output buffer
```

## Worked example

Save this as `example.c` in the component folder. Compile with `cc -std=c11 -Wall -Wextra -Werror -pedantic example.c -o example`, then run `./example`.

```c
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "size_descriptor.h"

int main(void) {
    char descriptor[80];

    if (sd_describe(3, descriptor, sizeof descriptor) != SD_OK) {
        return 1;
    }
    assert(strcmp(descriptor,
        "{\"descriptor_type\":\"copy_descriptor\",\"size\":3}") == 0);
    puts(descriptor);
    return 0;
}
```

Expected output:

```text
{"descriptor_type":"copy_descriptor","size":3}
```

**Boundary:** The number is supplied by the caller. The function does not measure an object or verify a memory region.

To move actual bytes between valid memory regions, see [Native byte copy](../006-native-byte-copy/README.md).

## Detailed contract and verification

C11 header-only utility. `sd_describe(size, dst, capacity)` formats a caller-asserted size as a JSON descriptor without a source pointer. A temporary buffer prevents partial destination writes on reported failure. Requires a valid writable span for successful output. No source content, pointer address, allocation, or verification of claimed size. The test oracle uses snprintf; no independent libc certification or platform parity.

Compile and run `cc -std=c11 -Wall -Wextra -Werror -pedantic test_size_descriptor.c -o test_size_descriptor` then `./test_size_descriptor` (four sizes across 257 capacities, plus null rejection).
