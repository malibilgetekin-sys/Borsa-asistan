#!/bin/bash
# Dedicated ephemeral GitHub runner only. Never target a connected physical phone.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
export ANDROID_SERIAL=emulator-5580
image='system-images;android-36;google_apis;x86_64'
if ! test -c /dev/kvm; then echo 'UNAVAILABLE: no KVM'; exit 0; fi
sudo chgrp "$(id -gn)" /dev/kvm
sudo chmod g+rw /dev/kvm
if ! sdkmanager "emulator" "platform-tools" "$image" >"$RUNNER_TEMP/bist-image.log" 2>&1 || ! test -d "$ANDROID_HOME/system-images/android-36/google_apis/x86_64"; then
  echo 'UNAVAILABLE: API 36 image'; exit 0
fi
echo no | avdmanager create avd -n bist16 -k "$image" -d pixel_6 >/dev/null
adb start-server
emulator -avd bist16 -port 5580 -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader_indirect -cores 2 -memory 3072 >"$RUNNER_TEMP/bist-emu.log" 2>&1 &
emu_pid=$!
trap 'kill "$emu_pid" 2>/dev/null || true' EXIT
for attempt in $(seq 1 150); do
    if [[ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]]; then break; fi
    sleep 2
done
[[ "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" == 1 ]]
[[ "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" == 36 ]]
adb shell input keyevent 82
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install distribution/BIST-Asistan-1.7.apk
component=com.kisiselborsa.asistani.migration/com.kisiselborsa.asistani.MainActivity
adb shell am start -W -n "$component"
sleep 3
adb shell uiautomator dump /sdcard/bist.xml >/dev/null
adb exec-out cat /sdcard/bist.xml > "$RUNNER_TEMP/ui.xml"
python3 - "$RUNNER_TEMP/ui.xml" <<'PY'
import sys,xml.etree.ElementTree as ET
nodes=ET.parse(sys.argv[1]).iter('node')
labels=[n.get('text') for n in nodes]
assert 'Mehmet Ali BIST Intelligence' in labels and 'Telefondan toplu aktarım' in labels, 'Main activity missing'
PY
adb install -r distribution/BIST-Asistan-1.7.apk
adb shell am start -W -n "$component"
sleep 3
adb shell pidof com.kisiselborsa.asistani.migration
echo 'PASS API 36 install, launch, portfolio import entry, same APK reinstall and restart'
