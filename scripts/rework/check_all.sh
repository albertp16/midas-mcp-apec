#!/bin/bash
# all checks of the fixed-base scheme open in MIDAS: drift, period, forces, column/beam ratio, MIDAS steel check.  usage: check_all.sh <tag> [base]; then scc_watch.py <tag>
# W = the folder that holds midas.py and rework/
W="$(cd "$(dirname "$0")/.." && pwd)"; cd "$W"; export PYTHONPATH="$W"; T=$1
B=${2:-F}   # base of the member groups and releases: F, or J for the models with the column at C / 11
if [ "$B" != "$T" ]; then cp rework/groups_$B.json rework/groups_$T.json; cp rework/frls_$B.json rework/frls_$T.json; fi; cp rework/frls_$B.json rework/frls.json
py rework/extract.py $T | grep -E "TOTAL|drift"
py rework/rayleigh.py $T
py rework/screen.py $T fetch > rework/${T}_screen.txt
py rework/scwb.py $T | head -5
