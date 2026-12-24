# CA statewide wildfire social-infrastructure loss — data & code

Statewide analysis matching licensed social-infrastructure facilities to wildfire
damage records and perimeters across California (manuscript RURAL-D-26-02433,
Journal of Rural Studies).

**Version 4 (December 2026).** See `CHANGELOG.md` for what changed. Since version 2
(October 2026), every facility outcome has been verified at the parcel
level: damage attribution by address-identity record linkage to the facility's own
CAL FIRE DINS inspection record replaces the earlier nearest-point-within-100 m
method, and every ambiguous record was hand-adjudicated. See `CHANGELOG.md` for
the substantive corrections and `code/` for the pipeline. All derived data files
in `data/` are regenerated from the verified dataset; numbers in earlier versions
of these files are superseded.

## Citation
Lambrou, N. (2026). *CA Wildfire Social Infrastructure Loss* [Data set]. Zenodo.
https://doi.org/10.5281/zenodo.20767275

This DOI represents all versions and always resolves to the latest one.

## Pipeline (code/)
1. `01_statewide_verified_sweep.py` — parcel-level record linkage of the facility
   inventory against the DINS master dataset for every incident; campus
   classification by damaged-structure share; operating-status routing with a
   review queue for ambiguous records.
2. `02_apply_adjudications.py` — applies the hand-adjudication rulings
   (public copy: `data/adjudication_log_deid.csv`) to produce the final dataset.
3. `03_enrollment_join.py` — CALPADS cumulative enrollment joined by CDS code for
   the fire's academic year.
4. `04_access_model.py` — E2SFCA baseline, per-fire drop attribution, and
   headline statistics; the full model specification (weight function, catchments,
   supply and demand definitions) is documented in the module docstring.
5. `05_absorption.py` — occupancy-adjusted skilled-nursing absorption from HCAI
   Long-Term Care Annual Utilization files.
6. `06_inperimeter_denominators.py` — within-perimeter operating-facility
   denominators (Table 2).
7. `09_tables_1_3_4.py` — Tables 1, 3 and 4 from the verified records. Runs on the
   files in `data/` alone.

`figures/` holds all 14 manuscript figures. `code/figures/07_figures_charts.py` makes
Figures 2–8, 13 and 14 from the files in `data/` alone. `code/figures/08_figures_maps.py`
makes Figures 10–12 and also needs public tract boundaries, fire perimeters, and
facility coordinates, which are removed here for de-identification. Figure 1 is a
conceptual diagram and Figure 9 a locator map.

`verified_matching.py` holds the shared helpers (ragged-CSV reader, address
normalization, DINS loading, distance guard).

The pipeline runs from the raw public agency downloads listed below; the
de-identified files in `data/` cannot regenerate it (coordinates are removed for
the sensitive categories by design).

## Sources (all obtained from public state listings, without special request)
- Damage inspections: CAL FIRE DINS master dataset (POSTFIRE_MASTER_DATA_SHARE).
- Fire perimeters: CAL FIRE historic fire perimeters.
- Health facilities: CA HCAI facility listings and Long-Term Care Annual
  Utilization files (public).
- Schools: CA Dept. of Education directory (public) and CALPADS cumulative
  enrollment files.
- Licensed care (elderly/disabled residential; childcare): CA Dept. of Social
  Services Community Care Licensing / CDPH (public listings).
- Social Vulnerability Index: CDC/ATSDR SVI 2022.

## De-identification
Hospitals, clinics, and schools are public institutions and appear at full detail.
Rows for **residential elderly/disabled care facilities** and **childcare facilities**
are generalized: facility name, street address, city, ZIP, and exact coordinates are
removed; the licensing number is replaced with a surrogate id. `facility_fire_level_results.csv`,
`facility_outcomes_verified.csv` and the adjudication log share one set of surrogates;
`facility_inventory_UNIFIED.csv` and `facility_svi.csv` share another, so the two groups
cannot be joined on `facility_id` for these categories;
location is retained only at census-tract level. These facilities include private
residences serving vulnerable and in some cases legally protected populations, so the
compiled, mapped, statewide file is not published at address precision even though the
underlying listings are individually public. The adjudication log is published in the
same de-identified form.

Facility-level microdata for these categories at finer resolution are available from the
author on request under a data-use agreement. Aggregate tables (by tract, fire, category,
subtype) are fully open.

## Known limitations carried in the data
- The May 2026 DSS licensing vintage retains closed-facility records only a few
  years back and holds no Paradise-area childcare or adult-residential records, so
  the 2018 Camp Fire's childcare and residential universes (numerators and
  denominators) are lower bounds.
- Pre-2018 DINS campaigns recorded essentially only damaged structures; 2017
  facilities appear only as destroyed-facility lower bounds
  (`data/pre2018_destroyed_lower_bounds.csv`).
- Adventist Health Feather River (Camp Fire) carries no DINS record despite
  documented fire damage; it appears as a documented functional closure
  (`bucket_v = functional_closure`), not as an imputed damage class.
