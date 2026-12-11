# Third-party notices — collected evidence and remaining review

PIMS source is MIT-licensed; third-party components retain their own terms. The collected Windows license texts in `ThirdPartyNotices/` come from the actual B5 build environment. Some are for build-only packages. The installer also stages the collected texts. The repository copy omits incidental Python source and bytecode captured by the collector.

Windows: CPython 3.14.11; Pillow 13.0.0 (including native codec notices in its LICENSE); cryptography 51.0.1; qrcode 8.2; PyInstaller 6.22.3; Tcl/Tk 9.0.5/9.0; SQLite 3.55.0 (verified in B5); OpenSSL 3.5.10 (CPython) and 4.1.1 (cryptography). Full native runtime attribution and applicable redistribution terms, including the installer tool and OpenSSL/Tcl/Tk, have not been independently reconciled against every bundled binary.

Android direct dependencies: ZXing Android Embedded 4.3.0, ZXing decoder, AndroidX Core 1.13.1, Fragment 1.6.2, Kotlin stdlib aligned through BOM 1.9.24. Related AndroidX and Kotlin libraries are transitively included. Upstream references: https://github.com/journeyapps/zxing-android-embedded ; https://github.com/zxing/zxing ; https://github.com/androidx/androidx ; https://github.com/JetBrains/kotlin ; https://github.com/Kotlin/kotlinx.coroutines . Major upstream projects use Apache-2.0; this is not a verified complete list of applicable copyright, LICENSE and NOTICE texts. The exact original resolved dependency graph is not supplied, and the APK does not contain LICENSE/NOTICE entries. Complete the Android redistribution notice review before public distribution.

These collected materials do not constitute a legal opinion or certification of license compliance.

## Attribution evidence supplement (December 9, 2026)

See `ThirdPartyNotices/Android/DEPENDENCIES.md`, `ThirdPartyNotices/Android/LICENSE-APACHE-2.0.txt`, `ThirdPartyNotices/Inno_Setup_7/LICENSE.txt` and `ThirdPartyNotices/Windows_Native_Attribution.md`. Offline resolution identified 34 unique Android components; readable APK version markers agree. Artifact-level notices and exact original graph remain unverified. The supplemental notices must accompany the binaries.

## Installation terms revision
The installer now displays the MIT license and CPython Windows redistribution conditions before interactive installation. The installer acceptance flow was physically tested by the maintainer. This does not establish complete third-party attribution or conclusively establish Microsoft redistribution authorization. The supplemental notices accompany the release assets.
