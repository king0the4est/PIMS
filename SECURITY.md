# Security
Use PIMS on trusted private networks. Never forward the synchronization port or share pairing QR codes. Verify SHA-256 checksums from the official release; checksum matching alone does not authenticate an untrusted download. The Android APK uses a permanent release certificate; Windows binaries are unsigned. Never disable antivirus or other security controls. Use only your own PIMS-generated backups. Backup checksums detect corruption, not malicious authorship; backups and recovery archives are unencrypted. Keep signing keys and local credentials private. Report suspected vulnerabilities privately through the maintainer contact or private reporting mechanism once established on GitHub. Do not include inventories, secrets or exploit details in public issues. No independent professional security audit is claimed.


## Backup security scope

Security scope: use only your own PIMS-generated backup files, including database-only backups. Do not verify or restore backups downloaded from other people or unknown sources. B5 contains SQLite 3.55.0, which includes fixes for the SQLite advisories reviewed against B4; the packaged DLL fingerprint and runtime version were verified. No database engine is guaranteed free of vulnerabilities. Checksum verification detects corruption, not malicious content. Local operation and read-only checks reduce exposure but do not eliminate it. See https://www.sqlite.org/cves.html. This release is not designed to safely inspect untrusted databases.

## User responsibilities and support

Maintain independent, current backups and verify that they can be restored. Only verify or restore your own PIMS-generated backups, including database-only backups. No warranty of security or uninterrupted operation, or commitment to future patches or support, is offered. See [Important use and warranty notice](DISCLAIMER.md) and [LICENSE](LICENSE).
