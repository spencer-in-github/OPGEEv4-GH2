#!/bin/bash
W=$1; A=$2; T=$3; B=$4; Y=$5
[ -s "$W/mcs/results/carbon_intensity_$B.csv" ] && exit 0
bash /home/claude/rerun/run_chunk.sh "$W" "$A" "$T" "$B" "$Y"
echo "$(date -u +%T) $W $B" >> /home/claude/r5/progress.log
