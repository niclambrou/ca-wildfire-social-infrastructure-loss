#!/usr/bin/env python3
"""E2SFCA accessibility model, per-fire attribution, and headline statistics.

Exact model specification (manuscript section 2.8):
  Weight   w(d) = (exp(-0.5 (d/d0)^2) - exp(-0.5)) / (1 - exp(-0.5)) for
           d <= d0, zero beyond (normalized Gaussian; Dai 2010).
  Catchments d0: hospitals 50 km, residential care 30 km, schools 12 km,
           childcare 8 km. Straight-line distances, California Albers
           (EPSG:3310), tract centroids.
  Demand   SVI tract populations: E_TOTPOP (hospitals), E_AGE65
           (residential), E_AGE17 (childcare, schools).
  Supply   licensed slots (childcare); licensed beds (residential);
           licensed beds with missing values imputed at the category
           median (hospitals/clinics); unit supply (schools).
  Baseline all inventoried facilities with coordinates (any licensing
           status; see manuscript limitations).

Per-fire attribution is exact: each facility's supply-to-demand ratio R_j
is independent of other facilities, so removing facility j lowers tract i's
access by R_j * w(d_ij), and per-fire drops sum to the all-fires drop.

Inputs:
  --tracts    gpkg/csv with FIPS, E_TOTPOP, E_AGE65, E_AGE17, geometry
  --inventory unified facility inventory csv (with coordinates)
  --losses    verified final facility dataset (02_apply_adjudications output)
  --out       output directory
"""
import argparse, os
import numpy as np, pandas as pd, geopandas as gpd
from scipy.spatial import cKDTree

CATCH = {'hospital_clinic': 50000.0, 'residential_elderly_disabled': 30000.0,
         'school': 12000.0, 'childcare_center': 8000.0}
POP = {'hospital_clinic': 'E_TOTPOP', 'residential_elderly_disabled': 'E_AGE65',
       'school': 'E_AGE17', 'childcare_center': 'E_AGE17'}

def wfun(d, d0):
    return (np.exp(-0.5 * (d / d0) ** 2) - np.exp(-0.5)) / (1 - np.exp(-0.5))

def supply(f, cat):
    cap = pd.to_numeric(f['capacity'], errors='coerce')
    if cat == 'school':
        return pd.Series(1.0, index=f.index)
    if cat == 'hospital_clinic':
        return cap.fillna(cap.median())
    return cap

def baseline(g, fac, cat):
    d0 = CATCH[cat]
    f = fac[fac['category'] == cat].copy()
    S = supply(f, cat)
    keep = S.notna() & (S > 0)
    f, S = f[keep], S[keep].to_numpy(float)
    txy = np.c_[g['cx'], g['cy']]
    fxy = np.c_[f['x'], f['y']]
    P = g[POP[cat]].to_numpy(float)
    tf, tt = cKDTree(fxy), cKDTree(txy)
    R = np.zeros(len(f))
    for j, idxs in enumerate(tf.query_ball_tree(tt, d0)):
        if not idxs:
            continue
        d = np.hypot(txy[idxs, 0] - fxy[j, 0], txy[idxs, 1] - fxy[j, 1])
        den = (P[idxs] * wfun(d, d0)).sum()
        R[j] = S[j] / den if den > 0 else 0.0
    A = np.zeros(len(g))
    for i, idxs in enumerate(tt.query_ball_tree(tf, d0)):
        if not idxs:
            continue
        d = np.hypot(fxy[idxs, 0] - txy[i, 0], fxy[idxs, 1] - txy[i, 1])
        A[i] = (R[idxs] * wfun(d, d0)).sum()
    return A

def facility_drop(g, xy, S, cat):
    d0 = CATCH[cat]
    txy = np.c_[g['cx'], g['cy']]
    d = np.hypot(txy[:, 0] - xy[0], txy[:, 1] - xy[1])
    w = np.where(d <= d0, wfun(d, d0), 0.0)
    P = g[POP[cat]].to_numpy(float)
    den = (P * w).sum()
    return (S / den if den > 0 else 0.0) * w

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tracts', required=True)
    ap.add_argument('--inventory', required=True)
    ap.add_argument('--losses', required=True)
    ap.add_argument('--include-functional-closures', action='store_true',
                    help='also remove documented functional closures (e.g. Feather River)')
    ap.add_argument('--out', default='access_out')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    g = gpd.read_file(a.tracts).to_crs(3310)
    g['cx'] = g.geometry.centroid.x
    g['cy'] = g.geometry.centroid.y

    inv = pd.read_csv(a.inventory, low_memory=False)
    inv = inv[inv['lat'].notna()].copy()
    p = gpd.GeoDataFrame(inv, geometry=gpd.points_from_xy(inv['lon'], inv['lat']), crs=4326).to_crs(3310)
    inv['x'], inv['y'] = p.geometry.x, p.geometry.y

    base = {cat: baseline(g, inv, cat) for cat in CATCH}
    bdf = pd.DataFrame({'FIPS': g['FIPS'].astype(str)})
    for cat in CATCH:
        bdf[f'acc_{cat}'] = base[cat]

    losses = pd.read_csv(a.losses, low_memory=False)
    buckets = ['complete_loss'] + (['functional_closure'] if a.include_functional_closures else [])
    L = losses[losses['bucket_v'].isin(buckets) & (losses['year'] >= 2018)].copy()
    lp = gpd.GeoDataFrame(L, geometry=gpd.points_from_xy(L['lon'], L['lat']), crs=4326).to_crs(3310)
    L['x'], L['y'] = lp.geometry.x, lp.geometry.y
    L['capacity'] = pd.to_numeric(L['capacity'], errors='coerce')

    rows, agg = [], []
    for (fire, cat), grp in L.groupby(['fire', 'category']):
        surf = np.zeros(len(g))
        med = pd.to_numeric(inv.loc[inv['category'] == cat, 'capacity'], errors='coerce').median()
        for _, r in grp.iterrows():
            S = 1.0 if cat == 'school' else (r['capacity'] if pd.notna(r['capacity']) else med)
            surf += facility_drop(g, (r['x'], r['y']), float(S), cat)
        b = base[cat]
        with np.errstate(divide='ignore', invalid='ignore'):
            pct = np.where(b > 0, surf / b * 100, 0.0)
        P = g[POP[cat]].to_numpy(float)
        for i in np.where(surf > 1e-12)[0]:
            rows.append(dict(FIPS=str(g['FIPS'].iloc[i]), fire=fire, category=cat,
                             drop=surf[i], drop_pct=pct[i]))
        agg.append(dict(fire=fire, category=cat, max_drop_pct=float(np.nanmax(pct)),
                        pop_ge25=int(P[pct >= 25].sum()), pop_ge50=int(P[pct >= 50].sum()),
                        tracts_ge25=int((pct >= 25).sum())))

    bdf.to_csv(os.path.join(a.out, 'baseline_access_by_tract.csv'), index=False)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, 'access_drop_by_fire_tract.csv'), index=False)
    pd.DataFrame(agg).sort_values(['category', 'fire']).to_csv(
        os.path.join(a.out, 'access_headlines_by_fire.csv'), index=False)
    print('done')

if __name__ == '__main__':
    main()
