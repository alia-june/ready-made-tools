# Linux object observation

**Linux-only · Read-only metadata observation**

[Collection](../README.md) · [Repository home](../../README.md) · [Source and test identities](../SOURCE-IDENTITIES-TRANCHE-03.json)


A Linux-only, standard-library Python research utility for observing metadata of a fixed-name snapshot object relative to a caller-owned directory descriptor.

## API

`object_probe.observe(dirfd, name, *, expected_size)` returns a status and metadata tuple. Requires Linux O_PATH, O_NOFOLLOW, O_CLOEXEC and dir_fd support. Only manifest.json, snapshot.sqlite3, snapshot.jsonl and snapshot.xml are admitted; expected size is bounded to 8 MiB.

`METADATA_MATCH` returns (device, inode, size, link count). The probe refuses nonregular objects, observed multiple links, device differences, size mismatches and malformed inputs. It opens an O_PATH descriptor, inspects metadata and closes only that descriptor. It does not read file contents, return a usable object handle, write files, terminate processes, or transmit observations.

## Boundaries

The caller must supply an already admitted, live, stable directory descriptor. The result is an observation, not proof of byte identity, ownership, mount identity, provenance, authorization, permanent alias exclusion or containment under hostile concurrent namespace changes. Same-size mutation is deliberately not detected. Do not treat matching metadata as permission for a later pathname open. POLICY_DENIED indicates PermissionError, not a policy-engine verdict. Device and inode numbers describe the observed host object; treat them as local operational metadata and do not publish live observations by default.

## Tests

From this directory, in disposable scratch space, run `python -B -m unittest -v test_object_probe` and repeat with `-OB`. The tests create, modify and remove only their own temporary fixtures, including a socket, FIFO and links. Linux capability or sandbox restrictions may affect execution.

Prior source-bound qualification on Linux 6.18.64 x86_64 and Python 3.13.5: 8/8 methods passed in each of ordinary and optimized modes, zero skips. These are recorded results, not a fresh publication run. No Windows or production qualification is claimed.

See ../SOURCE-IDENTITIES-TRANCHE-03.json and ../LICENSE. No parent recovery authority is conveyed.
