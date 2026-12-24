#!/usr/bin/env python3
"""Tables 1, 3 and 4 from the verified facility records.

Every count and SVI mean uses one source, data/facility_fire_level_results.csv
(2018-2025 rows): facilities linked to their own CAL FIRE damage inspection
record, plus Adventist Health Feather River, a documented functional closure
that has no inspection record. Tract SVI values come from data/facility_svi.csv.

Feather River is excluded from the SVI means, as are facilities with no census
tract or no SVI value for their tract (column in_svi_means).

Writes data/table1_verified_by_category.csv and
data/facility_outcomes_verified.csv. Run from the repository root.
"""
import pandas as pd

THEMES = ['RPL_THEMES', 'RPL_THEME1', 'RPL_THEME2', 'RPL_THEME3', 'RPL_THEME4']
FEATHER_RIVER, FEATHER_RIVER_TRACT = 'HCAI_106040875', '06007002000'

F = pd.read_csv('data/facility_fire_level_results.csv', dtype={'census_tract': str})
S = pd.read_csv('data/facility_svi.csv', dtype={'FIPS': str})
F = F[F['year'].between(2018, 2025)].copy()
F.loc[F['facility_id'] == FEATHER_RIVER, 'census_tract'] = FEATHER_RIVER_TRACT
F['outcome'] = F['bucket_v'].map(lambda b: 'survived' if b == 'no_damage' else 'lost_or_impacted')

# Table 1
t = F.groupby('category').agg(
    n_verified=('facility_id', 'size'),
    n_complete_loss=('bucket_v', lambda b: int((b == 'complete_loss').sum())),
    n_impacted=('bucket_v', lambda b: int(b.isin(['impacted', 'functional_closure']).sum())),
    n_survived=('bucket_v', lambda b: int((b == 'no_damage').sum()))).reset_index()
t.insert(4, 'n_lost_impacted', t['n_complete_loss'] + t['n_impacted'])
total = t.drop(columns='category').sum()
t.loc[len(t)] = ['total', *total.tolist()]
t.to_csv('data/table1_verified_by_category.csv', index=False)
print('Table 1\n', t.to_string(index=False))

# Facility outcomes with tract SVI; Tables 3 and 4
tract_svi = S.drop_duplicates('FIPS').set_index('FIPS')[THEMES]
O = F[['fire', 'year', 'facility_id', 'category', 'bucket_v', 'outcome', 'census_tract']].join(
    tract_svi, on='census_tract')
O['in_svi_means'] = O['RPL_THEMES'].notna() & (O['facility_id'] != FEATHER_RIVER)
O.to_csv('data/facility_outcomes_verified.csv', index=False)
M = O[O['in_svi_means']]
print('\nTable 3\n', M.groupby('outcome')[THEMES].mean().round(3).to_string())
print(M['outcome'].value_counts().to_string())
print('All CA', S[THEMES].mean().round(3).to_dict())
L = M[M['outcome'] == 'lost_or_impacted']
print('\nTable 4\n', L[L['fire'].isin(['Camp', 'Eaton', 'Palisades'])].groupby('fire')[THEMES].mean().round(2).to_string())
