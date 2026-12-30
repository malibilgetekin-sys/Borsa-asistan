#!/bin/bash
set -eu
(cd backend && python3 -B -m unittest discover)
out=$(mktemp -d)
jar=${JSON_TEST_JAR:-tests/lib/json-20240303.jar}
echo "3cf6cd6892e32e2b4c1c39e0f52f5248a2f5b37646fdfbb79a66b46b618414ed  $jar" | sha256sum -c -
javac -encoding UTF-8 -cp "$jar" -d "$out" $(find app/src/main/java -name '*.java' ! -name TokenRenewal.java ! -name AutoSync.java ! -name DeviceVault.java ! -name MainActivity.java ! -name PushApp.java ! -name AlertService.java ! -name ForInvestReader.java) app/src/projection/java/com/kisiselborsa/asistani/OcrRows.java tests/*.java
for f in tests/*.java; do name=$(basename "$f" .java); if [[ "$name" == VisibleQuoteTest || "$name" == TrialPageTest || "$name" == OcrRowsTest ]]; then name=com.kisiselborsa.asistani.$name; fi; java -ea -cp "$out:$jar" "$name"; done
python3 -B backend/contract_test.py "$out:$jar"
