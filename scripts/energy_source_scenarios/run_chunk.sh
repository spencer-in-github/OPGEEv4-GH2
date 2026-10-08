#!/bin/bash
# usage: run_chunk.sh CONFIG SCENARIO ANALYSIS TRIALS BATCHNO YEARS(comma)
cfg=$1; s=$2; A=$3; T=$4; B=$5; Y=$6
F=$(for y in ${Y//,/ }; do printf "${A}_Y$y,"; done | sed 's/,$//')
cd /home/claude/work/$cfg/$s || exit 1
source /home/claude/venv/bin/activate
PYTHONPATH=/home/claude/opg_run python -c "import sys; from opgee.tool import main; sys.argv=['opg','run','-a','$A','-b','10000','-B','$B','-m','mcs/merged_model.xml','-o','results','-n','-f','$F','-t','$T','-r','detailed','-s','mcs','-c','serial','-i']; main()" > log_$B.txt 2>&1
echo "done $cfg $s $T"
