#!/bin/bash
# Dedicated ephemeral GitHub runner only. Never target a connected physical phone.
set -euo pipefail
[[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted ]]
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
unset ANDROID_SERIAL
image='system-images;android-36;google_apis;x86_64'
if ! test -c /dev/kvm; then echo 'UNAVAILABLE: no KVM'; exit 0; fi
sudo chgrp "$(id -gn)" /dev/kvm
sudo chmod g+rw /dev/kvm
if ! sdkmanager "emulator" "platform-tools" "$image" >"$RUNNER_TEMP/bist-image.log" 2>&1 || ! test -d "$ANDROID_HOME/system-images/android-36/google_apis/x86_64"; then
  echo 'UNAVAILABLE: API 36 image'; exit 0
fi
export ANDROID_AVD_HOME="$HOME/.android/avd"
mkdir -p "$ANDROID_AVD_HOME"
avdmanager create avd -n bist16 -k "$image" -d pixel_6 <<<no
"$ANDROID_HOME/emulator/emulator" -list-avds | grep -Fx bist16
adb start-server
export QT_QPA_PLATFORM=offscreen
export ANDROID_EMULATOR_USE_SYSTEM_LIBS=1
log="$RUNNER_TEMP/bist-emu.log"
"$ANDROID_HOME/emulator/emulator" -avd bist16 -port 5554 -no-window -no-snapshot -no-audio -no-boot-anim -gpu swiftshader -accel on -no-metrics -cores 2 -memory 3072 >"$log" 2>&1 &
emu_pid=$!
trap 'kill "$emu_pid" 2>/dev/null || true' EXIT
export ANDROID_SERIAL=emulator-5554
diagnose() {
    adb devices
    grep -iE 'ERROR|FATAL|PANIC|fail|denied|invalid|not found|missing|unknown option' "$log" | tail -8 || true
    tail -4 "$log"
}
for attempt in $(seq 1 100); do
    if ! kill -0 "$emu_pid" 2>/dev/null; then diagnose; exit 1; fi
    if [[ "$(timeout 4 adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" == 1 ]]; then break; fi
    sleep 2
done
if [[ "$(adb shell getprop ro.boot.qemu | tr -d '\r')" != 1 && "$(adb shell getprop ro.kernel.qemu | tr -d '\r')" != 1 ]]; then
    diagnose; exit 1
fi
[[ "$(adb shell getprop ro.build.version.sdk | tr -d '\r')" == 36 ]]
adb shell input keyevent 82
adb shell wm size 1080x2400
adb shell wm density 340
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
adb install distribution/BIST-Asistan-1.7.apk
component=com.kisiselborsa.asistani.migration/com.kisiselborsa.asistani.MainActivity
adb shell am start -W -n "$component"
sleep 6
adb shell uiautomator dump /sdcard/bist.xml >/dev/null
adb exec-out cat /sdcard/bist.xml > "$RUNNER_TEMP/ui.xml"
python3 - "$RUNNER_TEMP/ui.xml" <<'PY'
import sys,xml.etree.ElementTree as ET
nodes=ET.parse(sys.argv[1]).iter('node')
labels=[n.get('text','').lower().replace('ı','i').replace('i̇','i') for n in nodes if n.get('package')=='com.kisiselborsa.asistani.migration']
assert 'mehmet ali bist intelligence' in labels and 'telefondan toplu aktarim' in labels, repr(labels[:12])
PY
adb install -r distribution/BIST-Asistan-1.7.apk
adb shell am start -W -n "$component"
sleep 3
adb shell pidof com.kisiselborsa.asistani.migration
echo 'PASS API 36 install, launch, portfolio import entry, same APK reinstall and restart'
