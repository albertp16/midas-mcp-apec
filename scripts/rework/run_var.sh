#!/bin/bash
# build a brace variant from scheme J, give the columns their shapes, analyse, check.  run_var.sh <tag> <X-col> <Y-col> [elem=shape ...]
W="$(cd "$(dirname "$0")/.." && pwd)"; cd "$W"; export PYTHONPATH="$W"; T=$1; X=$2; Y=$3; shift 3
py rework/add_brace.py brace/cfg_$T.json $T J > brace/build_$T.txt 2>&1 || { tail -5 brace/build_$T.txt; exit 1; }
grep -E "braces|design member|same shape" brace/build_$T.txt; bash rework/story.sh | grep -E "ANAL|SAVE|not found|DIALOG \["
py rework/coltry.py $T $X $Y "$@"; py rework/anal.py wait
bash rework/check_all.sh $T $T; py rework/brace_forces.py $T; py rework/brace_check.py $T ${RX:-6} ${RY:-6}; cat rework/${T}_screen.txt | cut -c1-170
