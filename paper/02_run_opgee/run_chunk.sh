#!/bin/bash
# Run one batch of Monte Carlo trials through OPGEEv4-GH2.
# usage: run_chunk.sh WORKDIR ANALYSIS TRIALS BATCHNO [YEARS (comma separated, default all 30)]
# e.g.   xargs -P 8 -L 1 bash run_chunk.sh < "$OPGEE_RUNS/jobs.txt"
W=$1; A=$2; T=$3; B=$4; Y=${5:-}
REPO=$(cd "$(dirname "$0")/../.." && pwd)
[ -s "$W/mcs/results/carbon_intensity_$B.csv" ] && exit 0
cd "$W" || exit 1
if [ -n "$Y" ]; then F=$(for y in ${Y//,/ }; do printf "${A}_Y$y,"; done | sed 's/,$//'); FARG="'-f','$F',"; else FARG=""; fi
PYTHONPATH="$REPO" python -c "import sys; from opgee.tool import main; sys.argv=['opg','run','-a','$A','-b','10000','-B','$B','-m','mcs/merged_model.xml','-o','results','-n',$FARG'-t','$T','-r','detailed','-s','mcs','-c','serial','-i']; main()" > log_$B.txt 2>&1
echo "done $W $T"
