# Changelog

## Initial public release — December 9, 2026

### Windows 1.3.0 B4 — accepted
- Refresh Pillow and cryptography, and restrict image decoders to advertised formats. Windows build, 55 regression tests, four GUI smoke tests, packaged self-test and targeted Sandbox photo/artwork backup/restore acceptance passed.

### Windows 1.3.0 B3 — tested baseline
- Local-first Windows inventory manager with custom project branding, categories, records, shared components, purchase and receipt tracking, photos and CSV export.
- Separate Wi-Fi pairing and synchronization controls, conflict detection and retry protection.
- Portable complete backup, integrity verification, restoration preview, safety backup and rollback.
- Restrict supported ZIP compression methods before decoding backup members; update packaged Python runtime and installer documentation.
- 52 automated regression tests, four GUI smoke checks and packaged self-test passed; B2-to-B3 upgrade and B3 backup/restore passed physical Windows Sandbox acceptance.

### Android 1.1.5
- Official PIMS launcher branding, QR pairing, offline editing, two-way local sync, manual file exchange and phone recovery after Windows restoration.
- Non-debug APK signed with permanent release certificate. Clean installation and replacement pairing physically tested on a second Samsung Galaxy S20 FE.
- Single paired Android device supported.

### Known limitations
Windows binaries unsigned; broad Android hardware compatibility and physical cross-network address changes unverified; unencrypted backup and recovery archives; public APK does not support development-only direct ADB synchronization. Some failure cases tested in simulation.

## Windows 1.3.0 B5 — accepted for functionality

- Update the bundled SQLite library to 3.55.0 using the official checksum-pinned Windows x64 archive. Preserve all other B4 dependency versions.
- Verify the exact DLL in the build runtime and packaged executable. No changes to inventory features or formats. Windows compilation, 55 regression tests, four GUI smoke tests, packaged self-test, B4-to-B5 upgrade and restoration of a B4 backup passed. Public distribution remains subject to the final redistribution review.
