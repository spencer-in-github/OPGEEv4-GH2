"""Shared locations for the paper's reproduction scripts. Every script imports this module, so the
whole pipeline runs from a fresh clone without editing paths.

  inputs/   sampled Monte Carlo inputs (fixed; committed)
  data/     processed OPGEE results the analyses start from (committed)
  outputs/  everything the analysis scripts write (tables, numbers, figures)
  runs/     raw OPGEE run directories, only needed to rerun the model (not committed; ~1.5 GB).
            Override with the environment variable OPGEE_RUNS.
"""
import os, sys
from pathlib import Path

PAPER = Path(__file__).resolve().parent
REPO = PAPER.parent
INPUTS = PAPER / 'inputs'
DATA = PAPER / 'data'
MC = DATA / 'mc'               # Monte Carlo results, onsite tail-gas power (5,186 solved developments)
POWER = DATA / 'power'         # imported-power results (5,782 developments: 5,186 + 596 composition fill)
EXTERNAL = DATA / 'external'   # eGRID, USGS prospectivity, state outlines
OUT = PAPER / 'outputs'
FIG = OUT / 'figures'
RUNS = Path(os.environ.get('OPGEE_RUNS', PAPER / 'runs'))
for p in (OUT, FIG):
    p.mkdir(parents=True, exist_ok=True)

CONFIGS = {'H2_rich_high_P_withGWP': 'H2_simple_water_inj', 'H2_rich_low_P_withGWP': 'H2_downhole_water_inj',
           'CH4_rich_high_P_withGWP': 'CH4_simple_water_inj', 'CH4_rich_low_P_withGWP': 'CH4_downhole_water_inj',
           'acid_dehyd_withGWP': 'acid_dehydration_water_inj', 'acid_agr_withGWP': 'acid_agr_water_inj'}
