# Changelog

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
