#!/bin/bash
set -eu
(cd backend && python3 -B -m unittest discover)
out=$(mktemp -d)
jar=${JSON_TEST_JAR:-"$out/json.jar"}
if [ ! -f "$jar" ]; then
  curl -fsSL --retry 2 https://repo.maven.apache.org/maven2/org/json/json/20240303/json-20240303.jar -o "$out/json.jar"
  jar="$out/json.jar"
fi
echo "3cf6cd6892e32e2b4c1c39e0f52f5248a2f5b37646fdfbb79a66b46b618414ed  $jar" | sha256sum -c -
javac -encoding UTF-8 -cp "$jar" -d "$out" $(find app/src/main/java -name '*.java' ! -name MainActivity.java ! -name PushApp.java ! -name AlertService.java) tests/*.java
for f in tests/*.java; do java -ea -cp "$out:$jar" "$(basename "$f" .java)"; done
python3 -B backend/contract_test.py "$out:$jar"
