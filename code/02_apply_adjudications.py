#!/usr/bin/env python3
"""Apply hand-adjudication rulings to the sweep output.

The sweep (01) routes ambiguous records to a review queue; each queue row is
ruled on by hand against licensing records, program documentation, and
post-fire reporting, and the rulings live in an adjudication log
(data/adjudication_log_deid.csv carries the de-identified public copy).
This script applies a rulings file with columns:
  facility_id, fire, action, bucket_v, capacity, note
where action is one of:
  remove        false positive; delete the row (e.g., a facility whose own
                parcel shows the damage belonged to neighbors)
  reclassify    set bucket_v to the given value (e.g., complete_loss ->
                impacted where the campus survived)
  add           append a verified row absent from the sweep (e.g., a
                facility the licensing vintage no longer carries, or a
                crosswalked parcel address)
Rows are then de-duplicated by (fire, year, category, address key, name stem)
so co-licensed programs at one site count once.
"""
import argparse
import pandas as pd

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sweep', required=True)
    ap.add_argument('--rulings', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    F = pd.read_csv(a.sweep, low_memory=False)
    R = pd.read_csv(a.rulings, low_memory=False)
    for _, r in R.iterrows():
        m = (F['facility_id'] == r['facility_id']) & (F['fire'] == r['fire'])
        if r['action'] == 'remove':
            F = F[~m]
        elif r['action'] == 'reclassify':
            F.loc[m, 'bucket_v'] = r['bucket_v']
            if isinstance(r.get('note'), str):
                F.loc[m, 'adjudication_note'] = r['note']
        elif r['action'] == 'add':
            F = pd.concat([F, r.to_frame().T.drop(columns=['action'])], ignore_index=True)
    key = (F['fire'].astype(str) + '|' + F['year'].astype(str) + '|' + F['category'].astype(str)
           + '|' + F.get('ak', F.get('address', '')).astype(str)
           + '|' + F['facility_name'].astype(str).str.upper().str[:14])
    F = F.loc[~key.duplicated()]
    F.to_csv(a.out, index=False)
    print('final rows:', len(F))

if __name__ == '__main__':
    main()
