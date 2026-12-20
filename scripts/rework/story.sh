#!/bin/bash
# analyse + save; answers MIDAS's story dialog (new nodes) by regenerating the story data
W="$(cd "$(dirname "$0")/.." && pwd)"; cd "$W"; export PYTHONPATH="$W"
py rework/anal.py save; r=$?
if [ $r -eq 3 ]; then
  py rework/dlg.py click "Check Changed Story Information" "Update Story Data ..."; sleep 4
  py rework/dlg.py click "Story Data" "Auto Generate Story Data..."; sleep 4; py rework/dlg.py | grep -A40 "Automatic" | head -30
  py rework/dlg.py click "Automatic Generation of Story Data" "OK"; sleep 4
  py rework/dlg.py click "Story Data" "Close"; sleep 3; py rework/anal.py wait; py rework/anal.py save
fi
