#include "byte_copy.h"
#include <assert.h>
#include <stdint.h>
int main(void) {
    unsigned char a[64], b[64];
    uint32_t state = 10006;
    assert(bc_copy(NULL, 0, NULL, 0) == BC_OK);
    assert(bc_copy(NULL, 1, a, 1) == BC_INVALID);
    assert(bc_copy(a, 1, NULL, 1) == BC_INVALID);
    for (unsigned k = 0; k < 10000; ++k) {
        for (size_t i = 0; i < sizeof a; ++i) a[i] = b[i] = (unsigned char)(i + k);
        state = state * 1664525u + 1013904223u;
        size_t src = (state >> 8) % 64;
        state = state * 1664525u + 1013904223u;
        size_t dst = (state >> 8) % 64;
        size_t limit = 64 - (src > dst ? src : dst);
        size_t n = (state >> 16) % (limit + 1);
        if (n) {
            assert(bc_copy(a + dst, n - 1, a + src, n) == BC_TOO_SMALL);
            assert(memcmp(a, b, 64) == 0);
        }
        memmove(b + dst, b + src, n);
        assert(bc_copy(a + dst, 64 - dst, a + src, n) == BC_OK);
        assert(memcmp(a, b, 64) == 0);
    }
    return 0;
}
