# Release ledger — v0.1.0

[Tool Factory](README.md) · [Reproduce](REPRODUCE.md) · [TODO](TODO.md)

All sixteen selected interfaces are publicly distributed as four research previews. The following commit links record publication of the unpacked source editions, not a production deployment or a GitHub release asset.

| Edition | Interfaces | Publication commit | Records |
| --- | --- | --- | --- |
| PUB-A | 5 | [7909453ab157](https://github.com/alia-june/ready-made-tools/commit/7909453ab1578a3df44856ee8d8ff3357abc5b57) | [README](pub-a/README.md) · [Manifest](pub-a/MANIFEST.json) · [Provenance](pub-a/PROVENANCE.json) · [Security](pub-a/SECURITY.md) · [License](pub-a/LICENSE) · [Notice](pub-a/NOTICE) |
| PUB-B | 4 | [ee4115d1c7da](https://github.com/alia-june/ready-made-tools/commit/ee4115d1c7daed16cc95665954a57780b848ae80) | [README](pub-b/README.md) · [Manifest](pub-b/MANIFEST.json) · [Provenance](pub-b/PROVENANCE.json) · [Security](pub-b/SECURITY.md) · [License](pub-b/LICENSE) · [Notice](pub-b/NOTICE) |
| PUB-C | 4 | [f696421ba83d](https://github.com/alia-june/ready-made-tools/commit/f696421ba83d91ec4e00f99a98c5fe09a3d55867) | [README](pub-c/README.md) · [Manifest](pub-c/MANIFEST.json) · [Provenance](pub-c/PROVENANCE.json) · [Security](pub-c/SECURITY.md) · [License](pub-c/LICENSE) · [Notice](pub-c/NOTICE) |
| PUB-D | 3 | [5d361080d8d9](https://github.com/alia-june/ready-made-tools/commit/5d361080d8d9a0f91b37dfac29101b6eb26409f5) | [README](pub-d/README.md) · [Manifest](pub-d/MANIFEST.json) · [Provenance](pub-d/PROVENANCE.json) · [Security](pub-d/SECURITY.md) · [License](pub-d/LICENSE) · [Notice](pub-d/NOTICE) |

## How to interpret a release

The manifests cover 13, 13, 18 and 19 files respectively, excluding the manifest itself. The four release directories therefore contain 14, 14, 19 and 20 files. The companion documentation is deliberately outside those directories so improving navigation does not change a recorded release.

The recorded qualification results describe the tested profiles and dependencies in the original READMEs. This ledger does not assert a fresh runtime test pass, independent legal review, independent witness, external runtime containment, or general cross-platform compatibility.

## Change discipline

For a code or test change, create a new explicitly versioned candidate, preserve the original evidence and notices, record the exact changed bytes, run the scoped qualification again, and review limitations before publication. Do not silently regenerate an old manifest to bless changed code. Documentation outside a release directory may evolve independently and must not broaden the underlying claims.
