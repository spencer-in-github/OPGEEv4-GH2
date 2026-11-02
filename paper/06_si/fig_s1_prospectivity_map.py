"""Supplementary Fig. 1: USGS geologic H2 prospectivity (Gelman et al. 2025, combined overall score `cos`)
overlaid with eGRID2023 subregions, coloured by whether the delivered emission factor is above or below the
methane-bearing break-even (full realization set, recompute.py).
Raster: H2_Prospectivity.gdb -> cos (NAD83(2011) CONUS Albers, EPSG:6350, 5 km) -> map_data/usgs_h2_prospectivity_cos.tif.
Subregions: EPA eGRID2023 subregion shapefile (map_data/egrid2023_subregions). States: us-atlas 3.0.1 states-10m.
"""
import numpy as np, pandas as pd, geopandas as gpd, rasterio, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'si'; OUT.mkdir(parents=True, exist_ok=True)
ref = pd.read_csv(OUT / 'reference_values.csv').set_index('group')
BE_CH4, BE_H2 = ref.loc['CH4', 'be_p50'], ref.loc['H2', 'be_p50']
ef = pd.read_csv(OUT / 'subregion_ci_rescaled_full.csv').set_index('sub').EF
# subregions serving the high-prospectivity areas named by Gelman et al. (2025); see the SI grid table
PROS = {'CAMX', 'SRVC', 'RFCE', 'NWPP', 'AZNM', 'ERCT', 'SPNO', 'SPSO', 'SRTV', 'MROW', 'RFCM', 'RMPA', 'SRMW', 'MROE'}

with rasterio.open(DATA / 'map' / 'usgs_h2_prospectivity_cos.tif') as s:
    a = s.read(1, masked=True); b = s.bounds; crs = s.crs
st = gpd.read_file(DATA / 'map' / 'states-10m.json', layer='states').set_crs(4326)
st = st[~st.id.isin(['02', '15', '60', '66', '69', '72', '78'])].to_crs(crs)
nat = st.dissolve()
eg = gpd.read_file(DATA / 'map' / 'egrid2023_subregions_simplified.geojson').to_crs(crs)
eg = eg[~eg.Subregion.isin(['AKGD', 'AKMS', 'HIMS', 'HIOA', 'PRMS'])]
eg = gpd.clip(eg, nat)
eg['EF'] = eg.Subregion.map(ef)

LO, HI = '#1f4e9c', '#b5452b'
fig, ax = plt.subplots(figsize=(10, 6.6))
im = ax.imshow(a, extent=(b.left, b.right, b.bottom, b.top), cmap='Greens', vmin=0.1, vmax=0.85, interpolation='nearest', zorder=1)
st.boundary.plot(ax=ax, color='white', lw=0.35, alpha=0.7, zorder=2)
# inset each outline 9 km so shared borders show both neighbours' colours side by side
eg['inner'] = eg.geometry.buffer(-9e3)
for hi in (False, True):
    g = eg[(eg.EF >= BE_CH4) == hi].set_geometry('inner')
    g.boundary.plot(ax=ax, color=HI if hi else LO, lw=1.3, zorder=3)
nat.boundary.plot(ax=ax, color='0.35', lw=0.6, zorder=2)
NUDGE = {'RFCE': (6e4, -3e4), 'NEWE': (5e4, 0), 'NYUP': (0, 0), 'SRMV': (-2e4, -8e4), 'RFCM': (3e4, -3e4),
         'SRVC': (5e4, -3e4), 'FRCC': (5e4, 0), 'SRMW': (-3e4, 0), 'MROE': (-8e4, -6e4), 'CAMX': (-8e4, 0),
         'ERCT': (0, -6e4), 'SRSO': (0, -6e4)}
for _, r in eg.iterrows():
    if np.isnan(r.EF) or r.geometry.area < 5e9: continue
    p = r.geometry.representative_point(); dx, dy = NUDGE.get(r.Subregion, (0, 0))
    pro = r.Subregion in PROS
    ax.text(p.x + dx, p.y + dy, f'{r.Subregion}\n{r.EF:.0f}', ha='center', va='center', fontsize=7.5 if pro else 6.8,
            fontweight='bold' if pro else 'normal', color='0.1' if pro else '0.35', zorder=6, linespacing=0.95,
            bbox=dict(boxstyle='round,pad=0.15', fc='white', ec='none', alpha=0.8))
x0, y0, x1, y1 = nat.total_bounds
ax.set_xlim(x0 - 5e4, x1 + 5e4); ax.set_ylim(y0 - 5e4, y1 + 5e4); ax.set_axis_off(); ax.set_aspect('equal')
cax = ax.inset_axes([0.60, -0.07, 0.38, 0.025])
cb = fig.colorbar(im, cax=cax, orientation='horizontal')
cb.set_label('USGS relative prospectivity for geologic hydrogen\n(combined score; darker = more prospective)', fontsize=8.5)
cb.ax.tick_params(labelsize=8); cb.outline.set_visible(False)
ax.legend(handles=[Line2D([], [], color=LO, lw=2, label=f'Below methane-bearing break-even ({BE_CH4:.0f}): grid import lowers mean CI'),
                   Line2D([], [], color=HI, lw=2, label=f'Above {BE_CH4:.0f}: onsite tail-gas generation is lower-carbon')],
          loc='upper left', bbox_to_anchor=(0.0, -0.01), fontsize=8, frameon=False, alignment='left', title_fontsize=8,
          title=f'eGRID2023 subregion, delivered EF (gCO$_2$eq/kWh)\nBold: serves a USGS high-prospectivity area\nOnly NYUP lies below the hydrogen-rich break-even ({BE_H2:.0f})')
plt.tight_layout()
plt.savefig(FIG / 'figS1_prospectivity_map.png', dpi=250, bbox_inches='tight'); plt.savefig(FIG / 'figS1_prospectivity_map.pdf', bbox_inches='tight')
