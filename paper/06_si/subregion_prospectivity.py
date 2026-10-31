"""Zonal USGS prospectivity (cos) per eGRID2023 subregion: mean, median, P90, area share >=0.6/0.7 and >= CONUS 80th percentile (shq5)."""
import numpy as np, geopandas as gpd, rasterio, rasterio.features, pandas as pd
from pathlib import Path
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import EXTERNAL as DATA, OUT as OUTROOT, FIG, POWER, MC
OUT = OUTROOT / 'si'; OUT.mkdir(parents=True, exist_ok=True)
with rasterio.open(DATA/'map'/'usgs_h2_prospectivity_cos.tif') as s:
    a=s.read(1,masked=True); tr=s.transform; crs=s.crs
eg=gpd.read_file(DATA/'map'/'egrid2023_subregions_simplified.geojson').to_crs(crs)
v=a.compressed(); q80=np.percentile(v,80); print('CONUS pct', np.percentile(v,[20,40,60,80,90]).round(3))
rows=[]
for _,r in eg.iterrows():
    m=rasterio.features.geometry_mask([r.geometry],a.shape,tr,invert=True) & ~a.mask
    x=a.data[m]
    if len(x)==0: continue
    rows.append(dict(sub=r.Subregion,shq5=(x>=q80).mean()*100,n=len(x),mean=x.mean(),p50=np.median(x),p90=np.percentile(x,90),sh60=(x>=0.6).mean()*100,sh70=(x>=0.7).mean()*100))
z=pd.DataFrame(rows).sort_values('mean'); print(z.round(3).to_string()); z.to_csv(OUT/'subregion_prospectivity.csv',index=False)
