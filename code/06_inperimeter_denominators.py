#!/usr/bin/env python3
"""Within-perimeter facility denominators (manuscript Table 2).

Point-in-polygon join of the facility inventory against CAL FIRE historic
fire perimeters for the panel years, with the operating-window filter
(open year <= fire year <= close year; unknown close dates kept). Name
collisions across years keep the largest polygon per (name, year). Table 2
combines these facilities with those that have a verified inspection record.
Table 1 uses verified inspection records only (09_tables_1_3_4.py).
"""
import argparse
import pandas as pd, numpy as np, geopandas as gpd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--perimeters', required=True)
    ap.add_argument('--inventory', required=True)
    ap.add_argument('--years', default='2018-2025')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    y0, y1 = (int(x) for x in a.years.split('-'))

    per = gpd.read_file(a.perimeters)
    per.columns = [c.upper() if c != 'geometry' else c for c in per.columns]
    ycol = 'YEAR_' if 'YEAR_' in per.columns else 'YEAR'
    per[ycol] = pd.to_numeric(per[ycol], errors='coerce')
    p = per[(per[ycol] >= y0) & (per[ycol] <= y1)].copy()
    p['area'] = p.geometry.to_crs(3310).area
    p = p.sort_values('area', ascending=False).drop_duplicates(subset=['FIRE_NAME', ycol])

    inv = pd.read_csv(a.inventory, low_memory=False)
    inv = inv[inv['lat'].notna()].copy()
    inv['first_year'] = pd.to_numeric(inv['first_year'], errors='coerce')
    inv['last_year'] = pd.to_numeric(inv['last_year'], errors='coerce').fillna(9999)
    pts = gpd.GeoDataFrame(inv, geometry=gpd.points_from_xy(inv['lon'], inv['lat']), crs=4326)

    j = gpd.sjoin(pts, p[['FIRE_NAME', ycol, 'geometry']].to_crs(4326), predicate='within', how='inner')
    j = j.rename(columns={'FIRE_NAME': 'fire', ycol: 'fire_year'})
    op = j[(j['first_year'].fillna(0) <= j['fire_year']) & (j['last_year'] >= j['fire_year'])]
    op.drop(columns='geometry').to_csv(a.out, index=False)
    print('in-perimeter operating-window rows:', len(op))
    print(op.groupby('category')['facility_id'].nunique())

if __name__ == '__main__':
    main()
