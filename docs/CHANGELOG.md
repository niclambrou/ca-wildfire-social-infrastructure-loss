# Changelog

## v4 — December 2026 (manuscript revision)

- Removed one false match from the Eaton childcare records: a facility in a
  different city, outside the fire perimeter, carried as "No Damage". Eaton
  in-perimeter childcare centers are now 9, of which 7 were destroyed (was 7 of
  10). Loss counts, displaced capacity, SVI means, and access results do not
  change.
- Table 1 rebuilt from one source. Its loss counts came from verified inspection
  records, but its total (135) came from the original point-in-polygon join,
  which omits lost facilities whose coordinates fall just outside the mapped
  perimeter. The base is now the 124 facilities with a verified record: 78 lost
  or impacted and 46 surviving. Loss counts do not change.
- `facility_svi.csv` still carried version 1 loss classifications. Those two
  columns are removed; the file is now only the statewide SVI baseline. Verified
  outcomes with tract SVI are in the new `facility_outcomes_verified.csv`, and
  `code/09_tables_1_3_4.py` reproduces Tables 1, 3 and 4 from it.
- Skilled-nursing absorption for the Camp Fire reported as a single ratio, 0.66
  (was 0.62–0.66): vacant beds at surviving Butte County facilities divided by
  displaced beds. The lower value estimated and subtracted vacancies for all
  three destroyed facilities, two of which filed no 2018 utilization.
- All 14 figures added in `figures/`; Figures 2–8 and 10–14 regenerated from the
  corrected data. The chart script now runs from the files in `data/`.
- Figures 13 and 14 regenerated with corrected labels, including Palisades
  displaced childcare slots (595, was printed as 685).
- Manuscript section numbers updated in code comments.
- Figure 11 framed to the fire perimeter and facilities, matching Figures 10 and 12.
- README gives the DOI that covers all versions.

## v3 — December 2026

- One Palisades preschool holding two licenses for a single program is counted
  once. Totals are 78 facilities lost or impacted: 61 complete losses and 17
  impacted, including Adventist Health Feather River.

## v2 — October 2026 (verification correction)

Attribution method replaced: each in-perimeter facility is now linked to the
CAL FIRE DINS inspection record for its own parcel by normalized address
identity (county-filtered, with a 2 km coordinate guard on fallback passes),
instead of to the nearest inspection point within 100 m. Campuses are
classified by the share of structures at Major/Destroyed. Every matched loss,
operating-status question, and ambiguous record was hand-verified; rulings are
in `data/adjudication_log_deid.csv`.

Headline totals are nearly unchanged — 79 facilities lost or impacted inside
2018–2025 perimeters, now 62 complete losses and 17 impacted (was 71 and 8) —
but the composition changes:

- Removed proximity false positives, including school losses previously
  attributed to the Dixie (Greenville Elementary: own parcels show No Damage),
  Creek (Pine Ridge Elementary: impacted, not destroyed), and Carr fires; a
  skilled-nursing facility previously counted in the Eaton total that survived;
  and a fire-name artifact ("6-5").
- Added verified losses previously missed, including six destroyed Pacific
  Palisades preschools (licensing status at the 2026 vintage had obscured
  operation at fire date; verified operating) and facilities dropped by an
  open-ended-license filter bug.
- Consolidated duplicate licenses at single sites (one residential facility had
  been counted three times).
- Separated functional closure from destruction: Adventist Health Feather River
  (damaged, never reopened, no DINS record), Paradise High School (spared,
  unusable until fall 2019), Palisades Charter High School (damaged, relocated),
  and Eliot Middle School (damaged and closed; its assessor parcel is
  2050 Lake Ave, not the directory address) are reported as impacted or
  functionally closed, with displaced enrollment reported on a separate line
  from destroyed-campus enrollment.
- School enrollment joined from CALPADS cumulative enrollment for the fire's
  academic year, replacing mixed-source figures.
- Access-model results regenerated: Camp residential-care maximum access drop
  91.9% (was 91.1%); Palisades childcare 62.2% affecting 6,086 children ≥25%
  (was 54.9% and 4,595); Camp childcare 17.9% on the verifiable (lower-bound)
  universe (was 78.6%). Skilled-nursing absorption: Eaton displaced beds 50
  (was 149), Los Angeles ratio ≈79 (was 27.6); Butte unchanged below one.
- Added `data/pre2018_destroyed_lower_bounds.csv` (2017 fire season) and
  `data/baseline access` columns retained in `access_desert_by_tract.csv`.

## v1 — initial deposit
Original submission version (nearest-point attribution).
