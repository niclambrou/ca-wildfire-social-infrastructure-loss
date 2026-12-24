#!/usr/bin/env python3
"""Occupancy-adjusted skilled-nursing absorption (manuscript section 2.6).

Absorption ratio = surviving county average daily vacant SN beds / displaced
SN beds, computed from the HCAI Long-Term Care Annual Utilization file for
the fire's reporting year. Surviving vacancy = sum over surviving SNFs of
(SN_LIC_BED_DAYS - SN_PAT_DAYS_FOR)/365, with the destroyed facilities
excluded by name so their own slack is not counted. For the Camp Fire two of
the three destroyed facilities filed no 2018 utilization; because destroyed
facilities are excluded, this does not affect the ratio (0.66), but the number
of displaced residents cannot be calculated directly.

Usage:
  05_absorption.py --ltc ltc18_util_data_final.xlsx --county BUTTE \
      --displaced 279 --exclude "CYPRESS MEADOWS" "PINE VIEW" "PARADISE POST"
"""
import argparse
import pandas as pd

def load_ltc(path):
    df = pd.read_excel(path, sheet_name='Page 1-5', header=0).iloc[4:].copy()
    for c in ['SN_LIC_BEDS', 'SN_LIC_BED_DAYS', 'SN_PAT_DAYS_FOR']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    return df

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ltc', required=True)
    ap.add_argument('--county', required=True)
    ap.add_argument('--displaced', type=float, required=True)
    ap.add_argument('--exclude', nargs='*', default=[])
    a = ap.parse_args()

    df = load_ltc(a.ltc)
    sub = df[df['COUNTY'].astype(str).str.upper().str.contains(a.county.upper())]
    sub = sub[sub['SN_LIC_BEDS'].fillna(0) > 0]
    nm = sub['FAC_NAME'].astype(str).str.upper()
    excl = nm.apply(lambda s: any(e.upper() in s for e in a.exclude))
    surv = sub[~excl]
    vacant = (surv['SN_LIC_BED_DAYS'] - surv['SN_PAT_DAYS_FOR']).sum() / 365.0
    occ = surv['SN_PAT_DAYS_FOR'].sum() / surv['SN_LIC_BED_DAYS'].sum()
    print(f'{a.county}: {len(sub)} SNFs, excluded {int(excl.sum())} ({nm[excl].tolist()})')
    print(f'surviving avg daily vacant beds: {vacant:.0f} | occupancy: {occ:.1%}')
    print(f'absorption ratio vs {a.displaced:.0f} displaced beds: {vacant / a.displaced:.2f}')

if __name__ == '__main__':
    main()
