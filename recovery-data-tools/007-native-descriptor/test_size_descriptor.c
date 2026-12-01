#include "size_descriptor.h"
#include <assert.h>
#include <stdint.h>
int main(void) {
    char a[256], b[256], expected[256];
    const size_t sizes[] = {0, 1, 42, SIZE_MAX};
    assert(sd_describe(0, NULL, 0) == SD_INVALID);
    for (size_t i = 0; i < sizeof sizes / sizeof sizes[0]; ++i) {
        int n = snprintf(expected, sizeof expected,
                         "{\"descriptor_type\":\"copy_descriptor\",\"size\":%zu}", sizes[i]);
        assert(n > 0 && (size_t)n < sizeof expected);
        for (size_t cap = 0; cap <= sizeof a; ++cap) {
            memset(a, 'x', sizeof a);
            memcpy(b, a, sizeof a);
            sd_status status = sd_describe(sizes[i], a, cap);
            if (cap <= (size_t)n) {
                assert(status == SD_TOO_SMALL);
            } else {
                assert(status == SD_OK);
                memcpy(b, expected, (size_t)n + 1);
            }
            assert(memcmp(a, b, sizeof a) == 0);
        }
    }
    return 0;
}
