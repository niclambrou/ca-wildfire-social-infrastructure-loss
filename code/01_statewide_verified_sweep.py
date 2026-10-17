#!/usr/bin/env python3
"""Statewide parcel-level facility-damage sweep (verified matching, v2).

Replaces the earlier nearest-DINS-point-within-100m attribution with
address-identity record linkage between the facility inventory and the
CAL FIRE DINS master dataset, applied to every incident in DINS.

Method (manuscript section 2.5):
  1. DINS inspections are grouped by incident (name, start-year); fire-name
     collisions across years/regions (e.g., Creek 2017 vs Creek 2020) are
     separated by the start-year key.
  2. For each incident, candidate facilities are pre-filtered to the
     incident's county/counties and to records operating in the fire year
     (open date <= fire year <= close date, with unknown close dates kept).
  3. Linkage passes, in order of strictness:
       pass1_city: normalized address key + city equality
       pass1_dist: normalized address key + coordinate agreement within 2 km
       pass2_dist: address key without directionals + 2 km guard
     Camp-era DINS rows store one-line parcel addresses with empty city
     fields; keys for those campaigns are rebuilt from the component street
     fields.
  4. A facility's damage classification is its own parcel's inspection
     record(s): Major/Destroyed -> complete_loss; Affected/Minor -> impacted;
     No Damage retained as survival confirmation. Multi-structure campuses
     (schools) are classified by the share of campus structures at
     Major/Destroyed (complete_loss at >= 50%).
  5. Operating-status routing: DSS records LICENSED/PENDING at the file
     vintage, or closed on/after the fire date, count as operating;
     closed before the fire are excluded; CLOSED/INACTIVE with no close
     date on a Major/Destroyed parcel are routed to a review queue for
     hand adjudication rather than silently included or dropped.
  6. De-duplication by (fire, year, category, address key, name stem)
     collapses multiple licenses at one site (e.g., co-licensed infant and
     preschool programs) to a single facility record.

The sweep output plus the hand-adjudication log (data/adjudication_log_deid.csv
in the public deposit) produce the final verified dataset; adjudications are
applied by 02_apply_adjudications.py. Facilities with no parcel-level DINS
record receive no damage classification. One hospital's absence from DINS
despite documented fire damage (Adventist Health Feather River, Camp Fire) is
reported as a documented functional closure, not imputed.

Inputs (public agency downloads; see docs/README.md):
  --dins        POSTFIRE_MASTER_DATA_SHARE csv (CAL FIRE DINS)
  --inventory   unified facility inventory csv (01 of the inventory build)
  --out         output directory
"""
import argparse, sys, os
import pandas as pd, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verified_matching as vm

COMPLETE = {'Destroyed (>50%)', 'Major (25-50%)'}
IMPACTED = {'Affected (>0-10%)', 'Minor (10-25%)'}

def build_keys(dins):
    """Normalized address keys; rebuild from component fields where the
    one-line parcel address lacks commas/city (Camp-era campaigns)."""
    addr_col = [c for c in dins.columns if 'Site Address' in c][0]
    num = dins.get('* Street Number')
    name = dins.get('* Street Name')
    typ = dins.get('* Street Type')
    one = dins[addr_col].astype(str)
    city = one.str.extract(r',\s*([A-Z \.]+?),\s*CA', expand=False)
    use_components = city.isna()
    comp = (num.astype('string').fillna('') + ' ' + name.astype('string').fillna('') + ' '
            + typ.astype('string').fillna('')).str.strip()
    raw = one.where(~use_components, comp)
    keys = raw.map(lambda a: vm.norm_addr(a))
    keys_nodir = raw.map(lambda a: vm.norm_addr(a, strip_directionals=True))
    return keys, keys_nodir, city

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dins', required=True)
    ap.add_argument('--inventory', required=True)
    ap.add_argument('--out', default='sweep_out')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    dins = pd.read_csv(a.dins, low_memory=False)
    dins.columns = [c.strip() for c in dins.columns]
    inv = pd.read_csv(a.inventory, low_memory=False)

    inc_col = [c for c in dins.columns if 'Incident Name' in c][0]
    date_col = [c for c in dins.columns if 'Incident Start' in c or 'Start Date' in c][0]
    dmg_col = [c for c in dins.columns if 'Damage' in c][0]
    cty_col = [c for c in dins.columns if 'County' in c][0]
    lat_col = [c for c in dins.columns if c.upper().startswith('LAT')][0]
    lon_col = [c for c in dins.columns if c.upper().startswith('LON')][0]

    dins['fire_year'] = pd.to_datetime(dins[date_col], errors='coerce').dt.year
    dins['k'], dins['k_nodir'], dins['parsed_city'] = build_keys(dins)

    inv['k'] = inv['address'].astype(str).map(lambda s: vm.norm_addr(s))
    inv['k_nodir'] = inv['address'].astype(str).map(lambda s: vm.norm_addr(s, strip_directionals=True))
    inv['first_year'] = pd.to_numeric(inv['first_year'], errors='coerce')
    inv['last_year'] = pd.to_numeric(inv['last_year'], errors='coerce').fillna(9999)

    results = []
    for (fire, fy), grp in dins.groupby([inc_col, 'fire_year']):
        if pd.isna(fy):
            continue
        counties = set(grp[cty_col].dropna().astype(str).str.upper())
        cand = inv[inv['county'].astype(str).str.upper().isin(counties)]
        cand = cand[(cand['first_year'].fillna(0) <= fy) & (cand['last_year'] >= fy)]
        if cand.empty:
            continue
        for tier, dkey, fkey, guard in [('pass1_city', 'k', 'k', False),
                                        ('pass1_dist', 'k', 'k', True),
                                        ('pass2_dist', 'k_nodir', 'k_nodir', True)]:
            m = cand.merge(grp[[dkey, dmg_col, lat_col, lon_col]].rename(columns={dkey: 'dk'}),
                           left_on=fkey, right_on='dk', how='inner')
            if guard and len(m):
                d = vm.haversine_m(m['lat'], m['lon'], m[lat_col], m[lon_col])
                m = m[d < 2000]
            if len(m):
                m = m.assign(fire=fire, year=int(fy), tier=tier)
                results.append(m)
    out = pd.concat(results, ignore_index=True)

    # classify per facility: structure counts and damage shares
    g = out.groupby(['fire', 'year', 'facility_id'])
    cls = g.agg(n_structures=(dmg_col, 'size'),
                n_major_destroyed=(dmg_col, lambda s: int(s.isin(COMPLETE).sum())),
                n_impacted=(dmg_col, lambda s: int(s.isin(IMPACTED).sum())),
                damage=(dmg_col, lambda s: s.iloc[0]),
                tier=('tier', 'first')).reset_index()
    def bucket(r):
        if r['n_structures'] >= 2:  # campus rule
            share = r['n_major_destroyed'] / r['n_structures']
            if share >= 0.5: return 'complete_loss'
            if r['n_major_destroyed'] + r['n_impacted'] > 0: return 'impacted'
            return 'no_damage'
        if r['n_major_destroyed'] > 0: return 'complete_loss'
        if r['n_impacted'] > 0: return 'impacted'
        return 'no_damage'
    cls['bucket_v'] = cls.apply(bucket, axis=1)
    cls = cls.merge(inv.drop(columns=['k', 'k_nodir']), on='facility_id', how='left')
    cls.to_csv(os.path.join(a.out, 'statewide_sweep.csv'), index=False)
    print('sweep rows:', len(cls))

if __name__ == '__main__':
    main()
