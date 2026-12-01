#ifndef RMT_BYTE_COPY_H
#define RMT_BYTE_COPY_H
#include <stddef.h>
#include <string.h>

/* Caller guarantees valid stable readable/writable spans. Overlap is allowed. */
typedef enum { BC_OK, BC_INVALID, BC_TOO_SMALL } bc_status;
static inline bc_status bc_copy(void *dst, size_t capacity,
                                const void *src, size_t count) {
    if (count == 0) return BC_OK;
    if (!src || !dst) return BC_INVALID;
    if (count > capacity) return BC_TOO_SMALL;
    memmove(dst, src, count);
    return BC_OK;
}
#endif
