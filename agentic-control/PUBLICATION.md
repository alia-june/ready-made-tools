# Public distribution preparation

Scope: v0.19 frozen kernel and post-freeze assurance. This is a sanitized research-review copy, not an authorization to publish or deploy.

- Original frozen and assurance archives verified against their original manifests before repackaging; originals remain unchanged.
- All 36 Python source/test files (including supplemental hammer) preserved byte-for-byte; Python syntax parsed successfully. No executable fixes or tranche 56.
- Removed 40 private workflow-summary/memory-register files across current and historical snapshots. Their technical decisions, errors, development history and validation records remain. Historical index references to omitted files may remain.
- Sanitized 17 text logs containing workspace paths or incidental process/address identifiers; retained test outcomes and warnings. Omitted the private nested frozen ZIP and redundant original integrity transcript.
- Latest technical assurance registers merged into `records/`; original cutoff technical records retained in `docs/records-v0.19-cutoff/`. Historical snapshots remain as research history.
- Root README, security warning, ignore rules and fresh public checksum inventory added. ZIP timestamps and permissions normalized; no original ZIP extra fields, comments, runtime databases or key files included.
- Targeted scans cover common credential markers, account names, email-like strings and private filesystem paths. These are not exhaustive secret or identity detection. Technical terminology, research history, synthetic fixture values and code remain potentially linkable. No guarantee of anonymity.

## Before making public

1. Confirm ownership, publication rights, source provenance, attribution and license. No license selected by this packaging pass.
2. Establish a vulnerability-reporting channel and approve disclosure of the two known security findings as research limitations.
3. Use an appropriately anonymized publishing identity if desired; repository metadata, commit author/email, organization links, tags and hosting accounts are outside this archive.
4. Keep production release on hold. No deployment, real effects, or security certification is authorized.

The original browser prototype and canonical schema are not included. Recorded test results are from the predecessor assurance run; no new full run was performed during packaging.
