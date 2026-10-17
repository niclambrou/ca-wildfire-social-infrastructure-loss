#!/usr/bin/env python3
"""Join CALPADS cumulative enrollment to affected schools.

Definition (manuscript section 2.6): enrollment is CALPADS cumulative
enrollment (AggregateLevel S, ReportingCategory TA, Charter 'All' where
split rows exist) for the academic year in which the fire occurred; the
fall census date precedes every panel fire, so counts are pre-fire. School
CDS code = county(2) + district(5) + school(7), carried in facility ids as
SCH_<CDS>.

Fire month decides the academic year: months July-December map to
year/year+1; January-June to year-1/year.

Inputs: --losses (verified final dataset), --calpads-dir holding
cenrollYYYY files named cenroll1718.txt ... cenroll2425.txt, --out.
Suppressed values ('*') are left missing and annotated.
"""
import argparse, glob, os, re
import pandas as pd, numpy as np

def load_year(path):
    df = pd.read_csv(path, sep='\t', dtype=str, low_memory=False, encoding='cp1252')
    df = df[(df['AggregateLevel'] == 'S') & (df['ReportingCategory'] == 'TA')]
    if 'Charter' in df.columns and (df['Charter'] == 'All').any():
        df = df[df['Charter'] == 'All']
    cds = df['CountyCode'].str.zfill(2) + df['DistrictCode'].str.zfill(5) + df['SchoolCode'].str.zfill(7)
    enr = pd.to_numeric(df['CumulativeEnrollment'], errors='coerce')
    return pd.DataFrame({'cds': cds, 'enr': enr}).dropna().groupby('cds')['enr'].max().to_dict()

def academic_year(fire_year, fire_month):
    y = int(fire_year) if (fire_month is None or int(fire_month) >= 7) else int(fire_year) - 1
    return f'{y}-{str(y + 1)[-2:]}'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--losses', required=True)
    ap.add_argument('--calpads-dir', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    files = {}
    for p in glob.glob(os.path.join(a.calpads_dir, 'cenroll*.txt')):
        m = re.search(r'cenroll(\d{2})(\d{2})', os.path.basename(p))
        if m:
            files[f'20{m.group(1)}-{m.group(2)}'] = p
    lookups = {ay: load_year(p) for ay, p in sorted(files.items())}
    print('CALPADS years loaded:', sorted(lookups))

    F = pd.read_csv(a.losses, low_memory=False)
    sch = F['category'] == 'school'
    F['enroll_ay'] = pd.Series(dtype='object')
    F['enrollment'] = np.nan
    for i in F[sch].index:
        fy = int(F.at[i, 'year'])
        month = F.at[i, 'fire_month'] if 'fire_month' in F.columns else None
        ay = academic_year(fy, month)
        if ay not in lookups:                       # nearest available vintage
            ay = min(lookups, key=lambda k: abs(int(k[:4]) - fy))
        cds = str(F.at[i, 'facility_id'])[4:]
        F.at[i, 'enroll_ay'] = ay
        e = lookups[ay].get(cds)
        if e is not None:
            F.at[i, 'enrollment'] = e
    F.to_csv(a.out, index=False)
    print('schools with enrollment:', int(F.loc[sch, 'enrollment'].notna().sum()), 'of', int(sch.sum()))

if __name__ == '__main__':
    main()
