#!/usr/bin/env bash
set -euo pipefail
BUILD_TOOLS=$(find "$ANDROID_HOME/build-tools" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
"$BUILD_TOOLS/apksigner" verify --verbose candidate/AURELIA-F0-debug.apk
"$BUILD_TOOLS/aapt" dump badging candidate/AURELIA-F0-debug.apk | grep "package: name='com.aurelia.empire'"
python3 studio/qa_smoke.py candidate/AURELIA-F0-debug.apk
python3 studio/qa_menu_capture.py
