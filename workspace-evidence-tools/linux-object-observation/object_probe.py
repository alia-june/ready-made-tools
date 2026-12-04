"""Linux-only metadata observation study; no byte reads or authority issuance."""
import os
import stat
import sys

NAMES = ('manifest.json', 'snapshot.sqlite3', 'snapshot.jsonl', 'snapshot.xml')
MAX_SIZE = 8 * 1024 * 1024


def supported():
    return (sys.platform.startswith('linux') and hasattr(os, 'O_PATH')
            and hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'O_CLOEXEC')
            and os.open in os.supports_dir_fd)


def observe(dirfd, name, *, expected_size):
    """Caller owns an already admitted, live, stable directory descriptor.

    Return observations only. No ownership, mount, race or provenance proof.
    A matching result must not be used to authorize a later pathname open.
    """
    if not supported():
        return ('UNSUPPORTED', ())
    if (type(dirfd) is not int or dirfd < 0 or type(name) is not str
            or name not in NAMES or type(expected_size) is not int
            or not 0 <= expected_size <= MAX_SIZE):
        return ('INPUT_REFUSED', ())
    try:
        root = os.fstat(dirfd)
        if not stat.S_ISDIR(root.st_mode):
            return ('ROOT_NOT_DIRECTORY', ())
        fd = os.open(name, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=dirfd)
    except FileNotFoundError:
        return ('MISSING', ())
    except PermissionError:
        return ('POLICY_DENIED', ())
    except OSError:
        return ('OBJECT_UNVERIFIED', ())
    try:
        obj = os.fstat(fd)
        if not stat.S_ISREG(obj.st_mode):
            return ('NONREGULAR_REFUSED', ())
        if obj.st_dev != root.st_dev:
            return ('DEVICE_MISMATCH', ())
        if obj.st_nlink != 1:
            return ('LINK_COUNT_REFUSED', ())
        if obj.st_size != expected_size:
            return ('SIZE_MISMATCH', ())
        return ('METADATA_MATCH', (obj.st_dev, obj.st_ino, obj.st_size, obj.st_nlink))
    except OSError:
        return ('OBJECT_UNVERIFIED', ())
    finally:
        os.close(fd)
