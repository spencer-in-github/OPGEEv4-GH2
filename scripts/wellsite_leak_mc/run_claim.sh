#!/bin/bash
# usage: run_claim.sh WORKDIR ANALYSIS TRIALS BATCHNO YEARS
# Shared-queue runner: claims a batch by mkdir in handoff/claims (skips batches already claimed or finished),
# runs it with run_chunk.sh, then copies its results to handoff/results/new_<config>/.
H="/mnt/project-files/Natural Hydrogen/scenarios/wellsite_leak_mc/handoff"
W=$1; B=$4; N=$(basename $W)
[ -f "$H/results/$N/gases_$B.csv" ] && exit 0
mkdir "$H/claims/${N}_$B" 2>/dev/null || exit 0
echo "$(hostname) $(date -u +%FT%TZ)" > "$H/claims/${N}_$B/owner"
bash "$H/run_chunk.sh" "$@"
mkdir -p "$H/results/$N"; cp $W/mcs/results/*_$B.csv "$H/results/$N/" 2>/dev/null
[ -f "$H/results/$N/gases_$B.csv" ] || rm -rf "$H/claims/${N}_$B"
