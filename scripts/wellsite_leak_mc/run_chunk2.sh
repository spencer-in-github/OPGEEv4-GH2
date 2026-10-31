#!/bin/bash
# run_chunk.sh plus a copy of the batch's results to the shared folder (survives container restarts)
W=$1; B=$4
bash /home/claude/rerun/run_chunk.sh "$@"
D="/mnt/project-files/Natural Hydrogen/scenarios/wellsite_leak_mc/raw/$(basename $W)"; mkdir -p "$D"
cp $W/mcs/results/*_$B.csv "$D/" 2>/dev/null
