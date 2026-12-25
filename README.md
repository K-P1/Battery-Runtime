<!-- Path: README.md | Purpose: Standalone Battery Run source and rebuild instructions | Last changed: 2026-12-25, document v1.6 versioned build output -->

# Battery Run v1.6

Standalone, offline battery runtime and charging calculator for a configurable battery bank and solar array. This archive contains the complete editable source of the v1.6 APK, not a patch to Aether.

## Files

- `index.html`: app markup and content.
- `style.css`: app styling and responsive layout.
- `app.js`: runtime, state-of-charge, AC charging, solar charging and saved-settings logic.
- `build.py`: original SDK-free Android build script; generates the binary Android manifest and DEX WebView wrapper, packages the HTML, and signs the APK using JDK command-line tools and Python cryptography.
- `test.py`: original browser regression tests using Playwright and Chromium.
- `requirements.txt`: Python dependency versions used for this package.
- `replacement_plan.tsv`: optional file mapping for the three original source files and the two new documentation/setup files. It is not needed for standalone development.

There are no separate Kotlin/Java source files, Gradle project files, images or external web assets required by the existing app. The Android wrapper is generated directly by `build.py`. This is not an Android Studio project.

## Edit and preview

Extract the archive into a dedicated folder. Open `index.html` in a modern browser, edit it with your preferred editor, and reload to see the changes. Browser persistence for local files can differ between browsers; the test suite simulates storage.

## Build on a computer

Install Python 3, a JDK with `keytool` and `jarsigner` on PATH, and install the Python dependencies:

```sh
python -m pip install -r requirements.txt
python build.py
```

The build script writes all generated artifacts to `dist/v1.6/`: the manifest, DEX, unsigned APK, signed v1 APK, final APK and local signing key. The Android app ID is `com.batteryrun.offline`, version code 7, minimum SDK 24, target SDK 29. For the next release, increase `VERSION` by `0.1` and `VERSION_CODE` by `1` in `build.py`.

When making a new release, update the visible HTML version, the version name and version code in `build.py` and the output filename. Increase the version code for upgrades.

## Run the tests

On Linux, install Chromium at `/usr/bin/chromium`, as expected by the original `test.py`, then run:

```sh
python test.py
```

For other operating systems, adjust the Chromium executable path in `test.py` to match your installation, or install Playwright Chromium (`python -m playwright install chromium`) and remove the explicit `executable_path` argument. The tests also produce three screenshots in the source directory. They are browser tests, not Android instrumentation tests.

## Signing and installation

The original private signing key is deliberately not distributed in this source archive. The original script automatically creates a local key if none exists; the embedded default password is for local development only. For a distributed release, use a private key and secure password handling instead. Back up your own signing key securely and do not commit it to source control.

A newly generated key will not match the previously distributed APK's signature. Android will not allow it to update the existing installation in place. Without the original signing key, uninstall the old app first (this may remove its saved settings), or use a distinct application ID for a separate installation. Keep the same key for future updates of your own build.

The APK build is a minimal custom packager, not the standard Android SDK toolchain. Device installation and behavior should be tested on Android before distribution.

## Calculation assumptions

Voltage-based SoC, battery health, the fixed 1.15 Peukert exponent and charging taper are estimates. AC charge time uses measured battery-side current; charging voltage determines displayed charging power. Solar charge time uses power left after the household load and modeled losses, subject to the charge-current limit. Actual charging time and runtime depend on battery condition and changing loads and solar production.
