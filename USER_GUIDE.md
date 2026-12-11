# PIMS User Guide
Windows 1.3.0 B5 · Android 1.1.5

## 1. Install Windows PIMS
Download the installer only from the official release. Compare the published SHA-256 value using PowerShell: `Get-FileHash -Algorithm SHA256 .\PIMS_Setup.exe`. If the values differ, do not run it. The installer and program are unsigned. Do not bypass security software. Follow the setup wizard; a desktop shortcut is optional. Open PIMS from Start. No separate Python installation is required. The public installer installs to the current user's Programs folder, not the development folder C:\PIMS.

## 2. Install Android PIMS
Download the signed APK from the same release. Verify its SHA-256 hash on the PC before transferring it to your phone, or use a trusted hash utility. Open the APK with Android's normal file installation workflow. Grant the source installation permission only as needed and revoke it afterward. The app requires Android 8.0 or newer; USB debugging is not required. Existing differently signed development APKs cannot be updated directly. Preserve pending edits and backups before uninstalling any existing app.

## 3. Create your project and divisions
Open TOOLS > Customize project and categories. Enter the project name and tagline, then use Save name and tagline. Create, rename, remove or reorder divisions using the controls in the same settings window. Review allocations before removing a division. Use the selector on the main screen for divisions that do not fit the visible list.

## 4. Add and manage components
Select + COMPONENT on Windows. Enter a descriptive name and any known model, supplier, location or notes. Record division allocations and quantities as applicable. Save changes; review possible duplicate prompts rather than automatically creating duplicate records. Search and use status views or Cards/List mode to locate records. Archive items you no longer want in active views; do not treat archiving as a backup.

## 5. Purchases and deliveries
Record purchased, received and used quantities separately. Totals are cumulative; a purchase of ten followed by receipt of five means purchased 10 and received 5. Record the actual cumulative received total after another delivery, or use the quick receipt control. Enter purchase costs consistently; PIMS displays spending in USD. Unknown quantities can remain blank. The shopping and delivery filters show outstanding requirements or purchases; review shared allocations before purchasing more.

## 6. Photos and custom appearance
Choose a component photograph using its image area. The Windows image selector supports common formats including PNG, JPEG, GIF, WebP and BMP. Use only files you created or trust. Photo input is limited to 15 MB and 5000 pixels per side. Customize project artwork in the project settings; image input is limited to 20 MB and 8000 pixels per side. The official PIMS identity and the project's customizable identity are separate. Images are converted for local storage and included in complete backups.

## 7. Pair a phone for the first time
Open PIMS on both devices and connect to the same trusted local network. On Windows select PAIR PHONE / WI-FI. On Android select Pair Wi-Fi / forget pairing, then Scan QR inside PIMS. Scan the QR displayed by your own PC; do not share it. Keep both screens open while pairing and synchronization complete. Check that the expected project and records appear on the phone.

## 8. Routine synchronization
Save your changes. Keep the phone screen open in PIMS and select SYNC PHONE / WI-FI on Windows. Wait for the result and verify that pending phone edits have cleared. Do not repeatedly use pairing for ordinary sync. If the PC address changes, re-pair on a trusted network. If the firewall prompts, permit only suitable private-network access. Never forward the port or disable security protections.

## 9. Resolve conflicts safely
If PC and phone changes conflict, PIMS rejects conflicting changes instead of silently applying them. On the phone use Export changes and keep that file. Transfer it privately to the PC and use TOOLS > Import phone changes; review the report. Export a fresh PC snapshot and use Import inventory + photos on Android. If prompted about unmatched edits, compare the displayed PC and phone values and choose Accept PC or Keep phone deliberately. Cancel if uncertain. Synchronize again and verify the records before deleting temporary copies.

## 10. Create and verify a complete backup
Select TOOLS > Create complete backup... and save the .pimsbackup file somewhere private outside the working inventory folder. Select TOOLS > Verify backup file... and choose the backup. Complete backups contain records, categories, photographs, artwork and supported settings; pairing secrets are excluded. The uncompressed limit is 2 GiB. Keep independent, current copies on trusted storage. Only verify backups you created with PIMS. Backups are not encrypted; integrity checks detect corruption but do not authenticate the author.

## 11. Restore inventory
Only verify or restore your own PIMS-generated backups, including database-only backups. Select TOOLS > Restore complete backup..., choose the file and review the preview. Confirm only if the selected backup is the intended inventory. PIMS makes a pre-restoration safety backup. After restoration, check quantities, categories, photos and settings. A restored inventory has a new identity, so old phone edits cannot automatically merge into it.

## 12. Reconnect after restoration
On the PC select TOOLS > Export phone snapshot and transfer that ZIP to the phone privately. On Android select Import inventory + photos. Review the different-inventory warning. Choose Save recovery & replace only when ready; select a private location for the verified recovery ZIP. If cancelled or recovery fails, the phone state should remain unchanged. The old edits in the recovery archive are for manual review; they are not automatically applied. Sync normally afterward, re-pairing if necessary.

## 13. Replace a phone
PIMS supports one paired Android device at a time. Sync outstanding edits on the old phone or export them before switching. On Windows select TOOLS > Reset Wi-Fi pairing, then PAIR PHONE / WI-FI and scan with the new phone. On the old phone you can use Pair Wi-Fi / forget pairing > Forget. Resetting pairing does not delete the inventory. Keep backups and the old phone's data until the replacement is confirmed.

## 14. Troubleshooting
- Cannot connect: keep both apps open, check the same trusted network, check private-network firewall rules, confirm the PC address and pair again if needed.
- Sync conflict: preserve phone edits and follow section 9; do not reset inventory to fix a conflict.
- Backup fails: verify available disk space and select the intended .pimsbackup. Preserve the existing inventory and safety backup if restoration reports an error.
- Missing pictures: check that the backup or phone snapshot included photos; CSV and database-only copies are not complete inventory backups.
- Windows warning: verify the source and hash; do not turn off security tools.
- Android install conflict: the public APK uses a permanent release signing key. Do not remove an existing installation until its data is backed up.

## 15. Privacy, data protection and known limits
No cloud account or subscription is required. Windows stores data in %LOCALAPPDATA%\PIMS\data; Android uses app-private storage. Windows uninstallation preserves data; Android uninstallation may remove local data. Keep unencrypted backups and recovery ZIPs private. Only trust files and pairing codes from your own devices or trusted sources. No public Internet port forwarding. Public Android APK does not support the development-only ADB run-as procedure. Use Wi-Fi or manual exchange. Windows upgrade testing covers B2 to B3 in Sandbox; physical cross-network address changes and wider Android device compatibility remain unverified. Some failure tests were simulated. No independent professional security audit has been performed.


## Backup security scope

Security scope: use only your own PIMS-generated backup files, including database-only backups. Do not verify or restore backups downloaded from other people or unknown sources. B5 contains SQLite 3.55.0, which includes fixes for the SQLite advisories reviewed against B4; the packaged DLL fingerprint and runtime version were verified. No database engine is guaranteed free of vulnerabilities. Checksum verification detects corruption, not malicious content. Local operation and read-only checks reduce exposure but do not eliminate it. See https://www.sqlite.org/cves.html. This release is not designed to safely inspect untrusted databases.

## 16. Important use and warranty notice

PIMS is free software provided **as is**, without warranty, subject to applicable law and the MIT License's limitation of liability. There is no guarantee of uninterrupted operation, security, data accuracy or fitness for a particular purpose, and no guaranteed support, updates or maintenance. Users are responsible for assessing suitability, verifying records and maintaining independent, current backups. PIMS is not intended for safety-critical or mission-critical operations. Only verify or restore your own PIMS-generated backups, including database-only backups. See [Important use and warranty notice](DISCLAIMER.md), [LICENSE](LICENSE) and [SECURITY.md](SECURITY.md).
