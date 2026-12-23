#!/bin/sh
# runs the example and compares it with the stored report
cd "$(dirname "$0")/.." || exit 2
( python3 confdiff.py old.json new.json
) 2>&1 | diff - tests/expected.txt && echo ok
