#!/bin/bash
# Run the plugin's local regression checks.
set -euo pipefail

cd "$(dirname "$0")/.."

node tests/hanzi_script.test.cjs
python3 -m unittest discover -s tests -q

if command -v qml6 >/dev/null 2>&1; then
    QT_ASSUME_STDERR_HAS_CONSOLE=1 QT_QPA_PLATFORM=offscreen \
        qml6 tests/hanzi_script_qml_test.qml
else
    echo "qml6 not found; skipped the Qt engine test" >&2
fi
