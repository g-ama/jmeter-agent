#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

JAVA_HOME="${JAVA_HOME:-/opt/homebrew/Cellar/openjdk@21/21.0.11/libexec/openjdk.jdk/Contents/Home}"
JMETER_BIN="${JMETER_BIN:-/Users/carlos/Downloads/apache-jmeter-5.6.3/bin/jmeter}"

rm -rf report results.jtl jmeter.log

JAVA_HOME="$JAVA_HOME" "$JMETER_BIN" \
  -n -t operations-load-test.jmx \
  -l results.jtl \
  -j jmeter.log \
  -e -o report

echo
echo "Done. Report: $(pwd)/report/index.html"
echo "        JTL: $(pwd)/results.jtl"
