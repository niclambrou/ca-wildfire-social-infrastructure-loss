#!/usr/bin/env python3
"""Figure generation. INPUT PATHS: edit the constants below to point to
local copies of the raw public inputs (see docs/README.md) and the verified
dataset produced by the pipeline (02/03 outputs)."""

"""Regenerate Figures 2-8, 13, 14 from the corrected dataset, matching the
submitted figures' style (colors, layout, annotation conventions)."""
import pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os

OUT = 'figs'
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.size': 13, 'axes.spines.top': False, 'axes.spines.right': False})

CRIMSON, ORANGE = '#B01F2E', '#F0943C'
PURPLE, GREEN, BLUE, GRAY = '#7B3F9E', '#1E7B45', '#2C6FAD', '#9E9E9E'
TEAL, COCORAL, VIOLET = '#2BA08F', '#E8674A', '#6A4C9C'
STEEL, DESERT = '#2E5F8A', '#B01F2E'

F = pd.read_csv('statewide_FINAL.csv')
F['capacity'] = pd.to_numeric(F['capacity'], errors='coerce')
panel = F[F['year'] >= 2018].copy()
li = panel[panel['bucket_v'].isin(['complete_loss', 'impacted'])].copy()
# Feather River: damaged, never reopened (functional closure; no DINS record)
fr = dict(fire='Camp', year=2018, category='hospital_clinic', bucket_v='impacted',
          capacity=100.0, facility_name='ADVENTIST HEALTH FEATHER RIVER')
li = pd.concat([li, pd.DataFrame([fr])], ignore_index=True)

# ---------------- Figure 2: fires ranked ----------------
t = li.pivot_table(index='fire', columns='bucket_v', values='category', aggfunc='size', fill_value=0)
t['total'] = t.sum(axis=1)
t = t.sort_values('total')
fy = li.groupby('fire')['year'].first()
labels = [f'{f} {int(fy[f])}' for f in t.index]
fig, ax = plt.subplots(figsize=(12.8, 0.62 * len(t) + 1.6))
ax.barh(labels, t['complete_loss'], color=CRIMSON, label='Complete loss')
ax.barh(labels, t.get('impacted', 0), left=t['complete_loss'], color=ORANGE,
        label='Impacted / functionally closed')
for i, (tot) in enumerate(t['total']):
    ax.text(tot + 0.4, i, str(int(tot)), va='center', fontsize=12)
ax.set_xlabel('Social-infrastructure facilities')
ax.set_title('California wildfires by social-infrastructure facilities lost or impacted, 2018–2025',
             fontweight='bold', fontsize=15, loc='left')
ax.legend(loc='lower right', frameon=False)
ax.set_xlim(0, t['total'].max() * 1.12)
fig.tight_layout(); fig.savefig(f'{OUT}/fig2_fires_ranked.png', dpi=160); plt.close(fig)

# ---------------- Figure 3: losses by category ----------------
inv = pd.read_csv('facility_inventory_UNIFIED.csv', low_memory=False)
denom = inv[inv['lat'].notna()].groupby('category')['facility_id'].size()
cat_lab = {'residential_elderly_disabled': 'Residential\n(elderly & disabled)',
           'childcare_center': 'Childcare centers', 'school': 'Schools',
           'hospital_clinic': 'Hospitals & clinics'}
tc = li.pivot_table(index='category', columns='bucket_v', values='fire', aggfunc='size', fill_value=0)
tc['total'] = tc.sum(axis=1)
tc = tc.sort_values('total')
fig, ax = plt.subplots(figsize=(11.2, 5.2))
ylabs = [cat_lab[c] for c in tc.index]
ax.barh(ylabs, tc['complete_loss'], color=CRIMSON, label='Complete loss')
ax.barh(ylabs, tc.get('impacted', 0), left=tc['complete_loss'], color=ORANGE,
        label='Impacted / functionally closed')
for i, c in enumerate(tc.index):
    tot, d = int(tc.loc[c, 'total']), int(denom[c])
    ax.text(tot + 0.4, i, f'{tot}  ({tot/d*100:.2f}% of {d:,})', va='center', fontsize=12, color='#555')
ax.set_xlabel('Facilities lost or impacted, 2018–2025')
ax.set_title('Losses by category (count, and share of all active facilities statewide)',
             fontweight='bold', fontsize=16, loc='left')
ax.legend(loc='lower right', frameon=False)
ax.set_xlim(0, tc['total'].max() * 1.5)
fig.tight_layout(); fig.savefig(f'{OUT}/fig3_losses_by_category.png', dpi=160); plt.close(fig)

# ---------------- Figure 4: three-fire composition ----------------
three = ['Eaton', 'Camp', 'Palisades']
cats = ['residential_elderly_disabled', 'childcare_center', 'school', 'hospital_clinic']
cols = {'residential_elderly_disabled': PURPLE, 'childcare_center': GREEN,
        'school': BLUE, 'hospital_clinic': GRAY}
legend_lab = {'residential_elderly_disabled': 'Residential (elderly & disabled)',
              'childcare_center': 'Childcare centers', 'school': 'Schools',
              'hospital_clinic': 'Hospitals & clinics'}
fig, ax = plt.subplots(figsize=(10.4, 6.2))
w = 0.2
for k, cat in enumerate(cats):
    vals = [int(((li['fire'] == f) & (li['category'] == cat)).sum()) for f in three]
    xs = np.arange(3) + (k - 1.5) * w
    ax.bar(xs, vals, width=w * 0.92, color=cols[cat], label=legend_lab[cat])
    for x, v in zip(xs, vals):
        if v: ax.text(x, v + 0.25, str(v), ha='center', fontsize=12)
ax.set_xticks(np.arange(3))
ax.set_xticklabels([f'{f}\n{int(fy[f])}' for f in three], fontsize=14)
ax.set_ylabel('Facilities lost or impacted')
ax.set_title('The three urban-conflagration fires drove most losses', fontweight='bold', fontsize=17)
from matplotlib.ticker import MaxNLocator
ax.yaxis.set_major_locator(MaxNLocator(integer=True))
ax.legend(ncol=2, frameon=False, fontsize=12, loc='upper right')
fig.tight_layout(); fig.savefig(f'{OUT}/fig4_three_fire_composition.png', dpi=160); plt.close(fig)

print('figures 2-4 done')

# ---------------- Figure 5: SVI distribution ----------------
import geopandas as gpd
svi = pd.read_csv('data/facility_svi.csv', dtype={'FIPS': str})
lk = svi.drop_duplicates('FIPS').set_index('FIPS')['RPL_THEMES'].pipe(pd.to_numeric, errors='coerce')
g = gpd.read_file('access_desert_by_tract.gpkg')[['FIPS', 'geometry']]
pts = gpd.GeoDataFrame(F, geometry=gpd.points_from_xy(F['lon'], F['lat']), crs=4326).to_crs(g.crs)
FJ = gpd.sjoin(pts, g, predicate='within', how='left')
FJ['svi'] = FJ['FIPS'].map(lk)
li_svi = FJ[(FJ['year'] >= 2018) & FJ['bucket_v'].isin(['complete_loss', 'impacted'])]['svi'].dropna()
surv_svi = FJ[(FJ['year'] >= 2018) & (FJ['bucket_v'] == 'no_damage')]['svi'].dropna()
all_svi = pd.to_numeric(svi['RPL_THEMES'], errors='coerce').dropna()
fig, ax = plt.subplots(figsize=(11.6, 6.4))
groups = [(f'All CA facilities\n(n≈{len(all_svi)//1000*1000:,})', all_svi, '#C9C9C9', '#9A9A9A'),
          (f'In perimeter,\nsurvived (n={len(surv_svi)})', surv_svi, '#A8DCD3', TEAL),
          (f'Lost or impacted\n(n={len(li_svi)})', li_svi, '#F2B8B5', '#C0392B')]
for i, (lab, d, fill, edge) in enumerate(groups):
    y = 2 - i
    bp = ax.boxplot(d, positions=[y], vert=False, widths=0.52, patch_artist=True, whis=(2, 98),
                    showfliers=False, medianprops=dict(color='black', lw=3))
    bp['boxes'][0].set(facecolor=fill, edgecolor=edge)
    for el in ['whiskers', 'caps']:
        for a in bp[el]: a.set(color=edge)
    if len(d) < 200:
        ax.scatter(d, np.full(len(d), y) + np.random.default_rng(1).uniform(-0.12, 0.12, len(d)),
                   s=18, color=edge, alpha=0.65, zorder=3)
    ax.text(d.median(), y + 0.33, f'median {d.median():.2f}', ha='center', fontsize=12, color='#444')
ax.axvline(all_svi.median(), color='gray', ls=':', lw=1)
ax.set_yticks([2, 1, 0]); ax.set_yticklabels([g[0] for g in groups], fontsize=14)
ax.set_xlim(0, 1)
ax.set_xlabel('Tract social vulnerability  (CDC SVI 2022 percentile — higher = more vulnerable)', fontsize=14)
ax.set_title('Facilities that burned sat in less-vulnerable tracts than CA average',
             fontweight='bold', fontsize=17, loc='left')
fig.tight_layout(); fig.savefig(f'{OUT}/fig5_svi_distribution.png', dpi=160); plt.close(fig)

# ---------------- Figure 6: SVI theme profiles ----------------
them = ['RPL_THEMES', 'RPL_THEME1', 'RPL_THEME2', 'RPL_THEME3', 'RPL_THEME4']
tlab = ['Overall', 'Socio-\neconomic', 'Age &\ndisability', 'Minority\nstatus', 'Housing &\ntransport']
lkA = svi.drop_duplicates('FIPS').set_index('FIPS')[them].apply(pd.to_numeric, errors='coerce')
FJ2 = FJ.join(lkA, on='FIPS', rsuffix='_t')
li2 = FJ2[(FJ2['year'] >= 2018) & FJ2['bucket_v'].isin(['complete_loss', 'impacted'])]
prof = {f: li2[li2['fire'] == f][them].mean() for f in ['Palisades', 'Camp', 'Eaton']}
prof['CA statewide'] = svi[them].apply(pd.to_numeric, errors='coerce').mean()
order = [('Palisades 2025', 'Palisades', TEAL), ('Camp 2018', 'Camp', '#C0392B'),
         ('Eaton 2025', 'Eaton', VIOLET), ('CA statewide', 'CA statewide', '#BDBDBD')]
fig, ax = plt.subplots(figsize=(11.2, 7.0))
w = 0.19
for k, (lab, key, col) in enumerate(order):
    vals = prof[key].values
    xs = np.arange(5) + (k - 1.5) * w
    ax.bar(xs, vals, width=w * 0.9, color=col, label=lab)
ax.axhline(0.5, color='gray', ls=':', lw=1)
ax.set_xticks(np.arange(5)); ax.set_xticklabels(tlab, fontsize=14)
ax.set_ylim(0, 0.8)
ax.set_ylabel('Tract social vulnerability\n(SVI percentile, higher = more vulnerable)', fontsize=14)
ax.set_title('Three fires, three community profiles', fontweight='bold', fontsize=18)
ax.text(0.5, 1.015, 'Mean CDC/ATSDR SVI 2022 across the social-infrastructure facilities lost or impacted in each fire',
        transform=ax.transAxes, ha='center', color='#777', fontsize=12.5)
ax.legend(ncol=4, frameon=False, loc='upper center', bbox_to_anchor=(0.5, -0.12), fontsize=12.5)
fig.tight_layout(); fig.savefig(f'{OUT}/fig6_svi_profiles.png', dpi=160); plt.close(fig)
print('figures 5-6 done')

# ---------------- Figures 7 & 8: access-desert populations ----------------
H = pd.read_csv('data/access_drop_by_fire_tract.csv', dtype={'FIPS': str})
gg = gpd.read_file('access_desert_by_tract.gpkg')
POP = {'hospital_clinic': 'E_TOTPOP', 'residential_elderly_disabled': 'E_AGE65',
       'school': 'E_AGE17', 'childcare_center': 'E_AGE17'}
gi = gg.set_index(gg['FIPS'].astype(str))
rows = []
for (fire, cat), sub in H.groupby(['fire', 'category']):
    P = gi.loc[sub['FIPS'], POP[cat]].to_numpy(float)
    pct = sub['drop_pct'].to_numpy(float)
    rows.append(dict(fire=fire, category=cat, pop25=int(P[pct >= 25].sum()),
                     maxpct=float(np.nanmax(pct))))
A = pd.DataFrame(rows)

fig, ax = plt.subplots(figsize=(10.8, 4.6))
cat_order = ['childcare_center', 'residential_elderly_disabled', 'school', 'hospital_clinic']
cat_cols = {'childcare_center': COCORAL, 'residential_elderly_disabled': VIOLET,
            'school': TEAL, 'hospital_clinic': GRAY}
short = {'childcare_center': 'Childcare\n(children <18)',
         'residential_elderly_disabled': 'Residential care\n(adults 65+)',
         'school': 'Schools\n(children <18)', 'hospital_clinic': 'Hospitals\n(all residents)'}
vals = [int(A[A['category'] == c]['pop25'].sum()) for c in cat_order]
bars = ax.bar([short[c] for c in cat_order], vals, color=[cat_cols[c] for c in cat_order], width=0.6)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 60, f'{v:,}', ha='center', fontsize=13)
ax.set_ylabel('People in tracts losing ≥25%\nof spatial access', fontsize=13)
ax.set_title('People in severe access deserts, by service, 2018–2025', fontweight='bold',
             fontsize=16, loc='left')
ax.text(0.0, 1.02, '', transform=ax.transAxes)
fig.tight_layout(); fig.savefig(f'{OUT}/fig7_desert_population_by_category.png', dpi=160); plt.close(fig)

# Fig 8
n_lost = li.groupby('fire')['category'].size()
fires8 = ['Camp', 'Palisades', 'North Complex', 'Eaton']
series8 = [('residential_elderly_disabled', 'Residential care (adults 65+)', VIOLET),
           ('childcare_center', 'Childcare (children <18)', COCORAL),
           ('school', 'Schools (children <18)', TEAL)]
fig, ax = plt.subplots(figsize=(12.4, 6.6))
w = 0.26
for k, (cat, lab, col) in enumerate(series8):
    vals = []
    for f in fires8:
        r = A[(A['fire'] == f) & (A['category'] == cat)]
        vals.append(int(r['pop25'].iloc[0]) if len(r) else 0)
    xs = np.arange(len(fires8)) + (k - 1) * w
    ax.bar(xs, vals, width=w * 0.94, color=col, label=lab)
ax.text(3, 180, '0 — all absorbed', color='#C0392B', fontsize=13, ha='center')
ax.set_xticks(np.arange(len(fires8)))
ax.set_xticklabels([f'{f.upper()}\n({int(n_lost.get(f, 0))} lost/impacted)' for f in fires8], fontsize=13)
ax.set_ylabel('People facing ≥25% loss of spatial access', fontsize=14)
ax.set_title('More facilities lost ≠ bigger access desert', fontweight='bold', fontsize=18, pad=56)
ax.text(0.5, 1.055, 'Residential = adults 65+; childcare & schools = children <18. Eaton lost the most facilities yet created no severe access\ndesert — dense, connected LA absorbed it. Camp (isolated) and the Palisades (ocean/mountain-bounded) had no nearby substitutes.',
        transform=ax.transAxes, ha='center', color='#777', fontsize=12)
ax.legend(frameon=False, fontsize=13, loc='upper right')
fig.tight_layout(); fig.savefig(f'{OUT}/fig8_desert_by_fire.png', dpi=160); plt.close(fig)
print('figures 7-8 done')

# ---------------- Figure 13: capacity vs desert ----------------
cl = panel[panel['bucket_v'] == 'complete_loss']
fig, axes = plt.subplots(2, 2, figsize=(13.6, 7.6))
f3 = ['Camp', 'Eaton', 'Palisades']
res_cap = [int(cl[(cl['fire'] == f) & (cl['category'] == 'residential_elderly_disabled')]['capacity'].sum()) for f in f3]
cc_cap = [int(cl[(cl['fire'] == f) & (cl['category'] == 'childcare_center')]['capacity'].sum()) for f in f3]
def desert(f, cat):
    r = A[(A['fire'] == f) & (A['category'] == cat)]
    return int(r['pop25'].iloc[0]) if len(r) else 0
res_des = [desert(f, 'residential_elderly_disabled') for f in f3]
cc_des = [desert(f, 'childcare_center') for f in f3]
panels = [(axes[0, 0], res_cap, STEEL, 'capacity displaced — beds (65+)'),
          (axes[0, 1], res_des, DESERT, 'people in ≥25% access desert'),
          (axes[1, 0], cc_cap, STEEL, 'capacity displaced — slots (<18)'),
          (axes[1, 1], cc_des, DESERT, 'people in ≥25% access desert')]
for ax, vals, col, xlab in panels:
    ax.barh(f3[::-1], vals[::-1], color=col, height=0.55)
    for i, v in enumerate(vals[::-1]):
        ax.text(v + max(vals) * 0.02 + 1, i, f'{v:,}', va='center', fontsize=12)
    ax.set_xlabel(xlab, fontsize=12)
    ax.set_xlim(0, max(max(vals) * 1.22, 10))
axes[0, 0].set_ylabel('Residential care', fontweight='bold', fontsize=14)
axes[1, 0].set_ylabel('Childcare', fontweight='bold', fontsize=14)
axes[0, 0].set_title('Absolute capacity removed', fontweight='bold', fontsize=15)
axes[0, 1].set_title('Spatial access desert', fontweight='bold', fontsize=15)
fig.suptitle('Capacity loss is real even where the access metric reads zero', fontsize=16, y=0.99)
fig.text(0.5, 0.012, 'Eaton removed bed/slot capacity comparable to Camp yet produced no ≥25% access desert: surviving facilities are counted as available\nsubstitutes (tested in the absorption figure). Camp childcare is a verified lower bound (licensing-vintage gap, §3.6).',
         ha='center', fontsize=10.5, style='italic')
fig.tight_layout(rect=[0, 0.06, 1, 0.97])
fig.savefig(f'{OUT}/fig13_capacity_vs_desert.png', dpi=160, bbox_inches='tight'); plt.close(fig)

# ---------------- Figure 14: absorption ----------------
fig, (axL, axR) = plt.subplots(1, 2, figsize=(14.6, 5.8))
axL.barh(1, 0.66, color='#C0392B', height=0.42)
axL.barh(0, 79.2, color=GREEN, height=0.42)
axL.text(0.70, 1.0, '0.62\u20130.66\u00d7', color='#C0392B', fontweight='bold', fontsize=15, va='center')
axL.text(85, 0.0, '79\u00d7', color=GREEN, fontweight='bold', fontsize=15, va='center')
axL.text(1.08, 0.62, '279 beds displaced vs \u2248183 vacant (Butte) \u2014 two destroyed SNFs filed no\n2018 utilization, so their own slack cannot be netted; below 1 in every treatment',
         fontsize=9.5, color='#444', va='center')
axL.text(1.08, -0.42, '50 beds displaced vs \u22483,958 vacant (Los Angeles, 88% occupancy)',
         fontsize=9.5, color='#444', va='center')
axL.set_xscale('log'); axL.set_xlim(0.4, 400); axL.set_ylim(-0.75, 1.75)
axL.axvline(1, color='black', ls='--', lw=1.2)
axL.set_yticks([1, 0]); axL.set_yticklabels(['Camp', 'Eaton'], fontsize=14)
axL.text(0.145, 1.015, '\u2190 shortfall', color='#C0392B', fontsize=11, ha='right', transform=axL.transAxes)
axL.text(0.155, 1.015, 'surplus \u2192', color=GREEN, fontsize=11, transform=axL.transAxes)
axL.set_xlabel('absorption ratio = surviving vacant beds \u00f7 displaced beds (log)', fontsize=12.5)
axL.set_title('Beds (skilled nursing): could be absorbed?', fontweight='bold', fontsize=15, pad=24)
cov = {'Butte': (0.09, 'displaced slots: Camp 58 (verified lower bound)'),
       'Los Angeles': (0.09, 'displaced slots: Eaton 371 + Palisades 685')}
for i, (cty, (v, note)) in enumerate(cov.items()):
    y = 1 - i
    axR.barh(y, v, color='#C8882A', height=0.42)
    axR.text(v + 0.02, y, f'{v:.2f}', color='#C8882A', fontweight='bold', fontsize=15, va='center')
    axR.text(0.3, y, note, fontsize=10, color='#444', va='center')
axR.axvline(1, color='black', ls='--', lw=1.2)
axR.set_xlim(0, 1.08); axR.set_ylim(-0.75, 1.75)
axR.set_yticks([1, 0]); axR.set_yticklabels(list(cov), fontsize=14)
axR.text(0.985, 1.015, '\u2190 deficit (no surplus)', color='#C0392B', fontsize=11, ha='right', transform=axR.transAxes)
axR.set_xlabel('coverage = licensed center slots \u00f7 children <18', fontsize=12.5)
axR.set_title('Slots (childcare): any surplus to absorb into?', fontweight='bold', fontsize=15, pad=24)
fig.suptitle('Beds had slack to absorb the loss; childcare slots did not', fontsize=16)
fig.text(0.5, -0.02, 'LA skilled nursing ran \u224888% full but its scale left thousands of vacant beds (Eaton absorbed); Butte could not (Camp). Childcare runs far below 1 space per child\n(\u224825.6% of working-parent children statewide, CA Child Care Portfolio 2023) \u2014 a deficit market with no surplus, so displaced slots are net losses everywhere.',
         ha='center', fontsize=10.5, style='italic')
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig(f'{OUT}/fig14_absorption.png', dpi=160, bbox_inches='tight'); plt.close(fig)
print('figures 13-14 done')
