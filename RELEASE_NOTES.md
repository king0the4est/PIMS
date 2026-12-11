# PIMS — initial public release

Free, customizable, local-first inventory management for Windows and Android, with no subscription or cloud account.

Windows 1.3.0 B5 + Android 1.1.5. Includes project divisions, component photos, purchase and receipt tracking, shared allocations, two-way Wi-Fi synchronization, offline phone edits, complete backups and safe restoration. One phone can be paired at a time.

Download the Windows installer, signed Android APK, source and user guide from Assets once published. Compare SHA-256 checksums. The Windows installer and program are unsigned; do not disable security protections. Backups and phone recovery files are unencrypted. Use trusted networks and trusted input files. See the README and user guide for installation, limitations and safe migration.

## Important use and warranty notice

PIMS is free software provided **as is**, without warranty, subject to applicable law and the MIT License's limitation of liability. There is no guarantee of uninterrupted operation, security, data accuracy or fitness for a particular purpose, and no guaranteed support, updates or maintenance. Users are responsible for assessing suitability, verifying records and maintaining independent, current backups. PIMS is not intended for safety-critical or mission-critical operations. Only verify or restore your own PIMS-generated backups, including database-only backups. See [Important use and warranty notice](DISCLAIMER.md), [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).

MIT License — Copyright (c) 2026 Project Seraph. Third-party software retains its own terms.


## Backup security scope

Security scope: use only your own PIMS-generated backup files, including database-only backups. Do not verify or restore backups downloaded from other people or unknown sources. B5 contains SQLite 3.55.0, which includes fixes for the SQLite advisories reviewed against B4; the packaged DLL fingerprint and runtime version were verified. No database engine is guaranteed free of vulnerabilities. Checksum verification detects corruption, not malicious content. Local operation and read-only checks reduce exposure but do not eliminate it. See https://www.sqlite.org/cves.html. This release is not designed to safely inspect untrusted databases.

The Windows installer includes an interactive installation agreement; review and accept it to proceed. Silent installation is disabled.
