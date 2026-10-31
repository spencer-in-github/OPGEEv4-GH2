#!/bin/bash
# usage: run_chunk.sh WORKDIR ANALYSIS TRIALS BATCHNO [YEARS(comma, default all 30)]
W=$1; A=$2; T=$3; B=$4; Y=${5:-}
grep -qxF "$W" /home/claude/rerun/skip.txt && { echo "skip $W $T"; exit 0; }
cd $W || exit 1
source /home/claude/venv/bin/activate
if [ -n "$Y" ]; then F=$(for y in ${Y//,/ }; do printf "${A}_Y$y,"; done | sed 's/,$//'); FARG="'-f','$F',"; else FARG=""; fi
PYTHONPATH=/home/claude/opg_run python -c "import sys; from opgee.tool import main; sys.argv=['opg','run','-a','$A','-b','10000','-B','$B','-m','mcs/merged_model.xml','-o','results','-n',$FARG'-t','$T','-r','detailed','-s','mcs','-c','serial','-i']; main()" > log_$B.txt 2>&1
echo "done $W $T"
