#!/bin/bash
set -eu
(cd backend && python3 -B -m unittest discover)
out=$(mktemp -d)
javac -encoding UTF-8 -d "$out" $(find app/src/main/java -name '*.java' ! -name MainActivity.java) tests/*.java
for f in tests/*.java; do java -ea -cp "$out" "$(basename "$f" .java)"; done
