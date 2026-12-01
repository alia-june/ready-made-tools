#ifndef RMT_SIZE_DESCRIPTOR_H
#define RMT_SIZE_DESCRIPTOR_H
#include <limits.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

/* Describes a caller-asserted size; never reads or accepts a source pointer. */
typedef enum { SD_OK, SD_INVALID, SD_TOO_SMALL, SD_FORMAT_ERROR } sd_status;
static inline sd_status sd_describe(size_t size, char *dst, size_t capacity) {
    char temp[sizeof(size_t) * CHAR_BIT + 64];
    if (!dst) return SD_INVALID;
    int n = snprintf(temp, sizeof temp,
                     "{\"descriptor_type\":\"copy_descriptor\",\"size\":%zu}", size);
    if (n < 0 || (size_t)n >= sizeof temp) return SD_FORMAT_ERROR;
    if ((size_t)n >= capacity) return SD_TOO_SMALL;
    memcpy(dst, temp, (size_t)n + 1);
    return SD_OK;
}
#endif
