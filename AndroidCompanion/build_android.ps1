$ErrorActionPreference = 'Stop'
try {
  $root = $PSScriptRoot
  $project = Join-Path $root 'android'
  $sdk = @($env:ANDROID_HOME,$env:ANDROID_SDK_ROOT,(Join-Path $env:LOCALAPPDATA 'Android\Sdk')) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
  if (!$sdk) { $sdk = Read-Host 'Paste the Android SDK location from Android Studio SDK Manager' }
  if (!$sdk -or !(Test-Path $sdk)) { throw 'Android SDK not found.' }
  if (!(Test-Path (Join-Path $sdk 'platforms\android-35\android.jar'))) { throw 'Android SDK Platform 35 is missing. Install it in Android Studio > SDK Manager.' }
  $env:ANDROID_HOME = $sdk
  $env:ANDROID_SDK_ROOT = $sdk
  # Use a private Java 17 installation. Never change machine/user JAVA_HOME.
  $tools = Join-Path $root 'build-tools'
  New-Item -ItemType Directory -Path $tools -Force | Out-Null
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  $jdk = Join-Path $tools 'jdk17'
  $java = Join-Path $jdk 'bin\java.exe'
  $javac = Join-Path $jdk 'bin\javac.exe'
  if (!(Test-Path $java) -or !(Test-Path $javac)) {
    Write-Host 'This build needs Java 17. Downloading Eclipse Temurin JDK 17 into the inventory folder only.' -ForegroundColor Cyan
    New-Item -ItemType Directory -Path $tools -Force | Out-Null
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = 'SilentlyContinue'
    $api = 'https://api.adoptium.net/v3/assets/latest/17/hotspot?architecture=x64&image_type=jdk&os=windows&vendor=eclipse'
    $release = @(Invoke-RestMethod -Uri $api | Where-Object { $_.binary.package.name -like '*.zip' }) | Select-Object -First 1
    if (!$release -or !$release.binary.package.checksum -or !$release.binary.package.link) { throw 'Could not retrieve the official JDK 17 download information.' }
    $archive = Join-Path $tools 'temurin17-download.zip'
    $stage = Join-Path $tools ('extract-' + [Guid]::NewGuid().ToString('N'))
    try {
      Invoke-WebRequest -UseBasicParsing -Uri $release.binary.package.link -OutFile $archive
      if ((Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash -ne $release.binary.package.checksum) { throw 'JDK download checksum did not match. No JDK was installed.' }
      Expand-Archive -LiteralPath $archive -DestinationPath $stage
      $extracted = Get-ChildItem -LiteralPath $stage -Directory | Where-Object { (Test-Path (Join-Path $_.FullName 'bin\java.exe')) -and (Test-Path (Join-Path $_.FullName 'bin\javac.exe')) } | Select-Object -First 1
      if (!$extracted) { throw 'The downloaded JDK archive has an unexpected layout.' }
      if (Test-Path $jdk) { throw "Incomplete JDK folder already exists at $jdk. Rename that folder and retry." }
      Move-Item -LiteralPath $extracted.FullName -Destination $jdk
    } finally {
      if (Test-Path $archive) { Remove-Item -LiteralPath $archive -Force }
      if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
    }
  }
  $releaseFile = Join-Path $jdk 'release'
  if (!(Test-Path $releaseFile) -or !((Get-Content -LiteralPath $releaseFile -Raw) -match '(?m)^JAVA_VERSION="17(?:\.|\")')) { throw 'The private JDK is not Java 17.' }
  $env:JAVA_HOME = $jdk
  $env:Path = (Join-Path $jdk 'bin') + ';' + $env:Path
  Write-Host "Using Java 17: $jdk" -ForegroundColor Green
  ('sdk.dir=' + ($sdk -replace '\\','/')) | Set-Content -Encoding ASCII (Join-Path $project 'local.properties')
  $gradleHome = Join-Path $tools 'gradle-8.9'
  $gradle = Join-Path $gradleHome 'bin\gradle.bat'
  if (!(Test-Path $gradle)) {
    $url = 'https://services.gradle.org/distributions/gradle-8.9-bin.zip'
    $archive = Join-Path $tools 'gradle-8.9-download.zip'
    $checksumFile = Join-Path $tools ('gradle-checksum-' + [Guid]::NewGuid().ToString('N') + '.txt')
    try {
      # Windows PowerShell may expose HTTP response Content as bytes, not text.
      Invoke-WebRequest -UseBasicParsing -Uri ($url + '.sha256') -OutFile $checksumFile
      $expected = [System.IO.File]::ReadAllText($checksumFile).Trim()
      if ($expected -notmatch '^[A-Fa-f0-9]{64}$') { throw 'Invalid Gradle checksum.' }
      Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
      if ((Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash -ne $expected) { throw 'Gradle checksum mismatch.' }
      Expand-Archive -LiteralPath $archive -DestinationPath $tools
    } finally {
      if (Test-Path $checksumFile) { Remove-Item -LiteralPath $checksumFile -Force }
      if (Test-Path $archive) { Remove-Item -LiteralPath $archive -Force }
    }
  }
  Push-Location $project
  try { & $gradle "-Dorg.gradle.java.home=$jdk" --no-daemon :app:assembleDebug; if ($LASTEXITCODE -ne 0) { throw "Gradle failed ($LASTEXITCODE)." } } finally { Pop-Location }
  $apk = Join-Path $project 'app\build\outputs\apk\debug\app-debug.apk'
  if (!(Test-Path $apk)) { throw 'Build did not produce an APK.' }
  # Inspect class definitions in every DEX, not just dependency declarations.
  & $java (Join-Path $root 'VerifyScannerDex.java') $apk
  if ($LASTEXITCODE -ne 0) { throw 'APK scanner dependency verification failed. Do not install this build.' }
  Copy-Item $apk (Join-Path $root 'PIMS-Inventory.apk') -Force
  Write-Host "BUILD SUCCESS: $root\PIMS-Inventory.apk" -ForegroundColor Green
} catch { Write-Host $_ -ForegroundColor Red; exit 1 }
