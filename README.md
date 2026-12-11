# PIMS — Personal Inventory Management System

![Official PIMS artwork](assets/pims.png)

PIMS is free, local-first inventory software for Windows with an Android companion. Organize components, track purchases and deliveries, share parts across project divisions, and synchronize with your phone without a cloud account or subscription.

## Important use and warranty notice

PIMS is free software provided **as is**, without warranty, subject to applicable law and the MIT License's limitation of liability. There is no guarantee of uninterrupted operation, security, data accuracy or fitness for a particular purpose, and no guaranteed support, updates or maintenance. Users are responsible for assessing suitability, verifying records and maintaining independent, current backups. PIMS is not intended for safety-critical or mission-critical operations. Only verify or restore your own PIMS-generated backups, including database-only backups. See [Important use and warranty notice](DISCLAIMER.md), [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).

## Downloads

The initial release pairs Windows **1.3.0 B5** with Android **1.1.5**. Once published, use the official repository's Releases page to download `PIMS_Setup.exe`, `PIMS-Inventory.apk`, the user guide and `SHA256SUMS.txt`. Verify the file hashes against the official release. Windows binaries are unsigned; do not disable security software. Android is release-signed.

## Requirements

- Windows 10 or 11, 64-bit compatible; no separate Python installation needed. The installer uses a per-user installation and normally needs no administrator privileges.
- Android 8.0 or newer (configured minimum). Physical testing covered two Samsung Galaxy S20 FE phones; wider device compatibility is not established.
- For wireless synchronization, a trusted local network reachable by both devices. Internet service itself is not required.

## Install and get started

1. Download `PIMS_Setup.exe` from the official release, verify its SHA-256 checksum and run the setup wizard if Windows security permits. Read and accept the installation agreement to continue. Choose the optional desktop shortcut if desired.
2. Launch PIMS from Start. New installations begin with an empty inventory. Existing local inventory is retained on uninstall; back up before updates.
3. Select **TOOLS > Customize project and categories**. Enter your project name and tagline, customize your artwork and manage your project divisions. Save the settings.
4. Select **+ COMPONENT**. Record the part name, model, quantities, costs, supplier, location, notes and allocations as applicable. Save it. Select a component's photograph area to add an image. Use only trusted images.
5. On Android, verify and install `PIMS-Inventory.apk` using the operating system's normal installation workflow. If your phone temporarily requires permission to install from the chosen file source, revoke that permission afterward. Do not install over an APK with a different signing certificate; export your inventory and preserve pending edits first. No USB debugging is required.

## Inventory management

Use the project division selector, search, status filters, and Cards/List selector to navigate. Shared components are single master records allocated to multiple divisions, rather than duplicate purchases. Record actual cumulative purchased and received totals, not the size of the latest shipment; leave unknown quantities blank. Use the quick receiving control when a shipment arrives. Purchased, received and used amounts track different events. Recorded costs and quantities support shopping and delivery views. Export CSV from TOOLS for a tabular copy; CSV is not a complete backup.

## Wi-Fi pairing and synchronization

On the PC, select **PAIR PHONE / WI-FI**. Keep the Android app open on the same trusted private network. On the phone select **Pair Wi-Fi / forget pairing > Scan QR inside PIMS** and scan your PC's code privately. Allow camera permission when needed. Initial synchronization imports the PC inventory. For future exchanges, keep the phone app open and select **SYNC PHONE / WI-FI** on Windows. A routine sync does not require a new QR scan. If the PC address changes, use pairing again. Never share the pairing QR or forward the synchronization port. If a firewall prompt occurs, allow only appropriate private-network access; do not disable the firewall.

Only one Android device can be paired at a time. Synchronize pending changes before replacing your phone. Use **TOOLS > Reset Wi-Fi pairing** on Windows, then pair the replacement phone. Resetting pairing does not delete inventory, and changing phones does not require uninstalling the Android app.

If a conflict occurs, stop and preserve pending phone edits via **Export changes**. Transfer that file privately and use **TOOLS > Import phone changes** to review the conflict; export a fresh PC snapshot, import it on the phone, and explicitly resolve unmatched pending edits. Keep copies until you verify the intended result. Do not blindly overwrite either device.

## Backups and restoration

- **TOOLS > Create complete backup...** saves a `.pimsbackup` including the database, categories, records, supported settings, photos and custom artwork. Limit: 2 GiB uncompressed. Pairing secrets are excluded.
- **TOOLS > Verify backup file...** checks integrity. A checksum does not establish that a file came from a trustworthy person. Use only your own PIMS-generated backups.
- **TOOLS > Restore complete backup...** displays a preview and confirmation. Restoration replaces the inventory and creates a pre-restoration safety backup. Verify the restored records, photos and settings before discarding other copies.
- Restoring changes the inventory identity. On Windows export a fresh snapshot using **TOOLS > Export phone snapshot**. Transfer it privately to your phone. On Android choose **Import inventory + photos**, select the new snapshot, and review the recovery warning. Choose **Save recovery & replace** only if you intend to replace the phone inventory. Save the recovery ZIP privately; old edits remain there for manual review, not automatic merging. Resume normal sync or pair again if needed.

Portable backups and phone recovery ZIPs are not encrypted. Database-only backups are not substitutes for a complete backup including photos and artwork.

## Troubleshooting and privacy

See `USER_GUIDE.md`, `PRIVACY.md` and `SECURITY.md`. PIMS stores inventory locally in `%LOCALAPPDATA%\PIMS\data` and Android app-private storage. Network synchronization uses authenticated HTTPS with certificate pinning. Use trusted files and trusted private networks; do not expose the sync port to the public Internet. Direct ADB sync is development-only and unavailable in the public non-debug APK. Use Wi-Fi or manual file exchange.

Windows B2-to-B3 upgrade and B3 backup/restore passed physical acceptance in Windows Sandbox. B4 passed a fresh installation and targeted photo, custom artwork, complete backup/restore and persistence checks. The B4-to-B5 in-place upgrade, restoration of a B4 backup under B5, inventory quantities and persistence passed user-confirmed Windows Sandbox testing. B3-to-B4 in-place upgrade was not separately tested. Broader cross-version upgrades, cross-network physical testing and wider Android device compatibility are not established. Some network interruptions were simulated. The application is not independently security-certified.

## License and source

PIMS is distributed under the MIT License, Copyright (c) 2026 Project Seraph. Third-party software retains its own license terms. See `LICENSE`, `THIRD_PARTY_NOTICES.md` and `BUILD.md`.


## Backup security scope

Security scope: use only your own PIMS-generated backup files, including database-only backups. Do not verify or restore backups downloaded from other people or unknown sources. B5 contains SQLite 3.55.0, which includes fixes for the SQLite advisories reviewed against B4; the packaged DLL fingerprint and runtime version were verified. No database engine is guaranteed free of vulnerabilities. Checksum verification detects corruption, not malicious content. Local operation and read-only checks reduce exposure but do not eliminate it. See https://www.sqlite.org/cves.html. This release is not designed to safely inspect untrusted databases.
