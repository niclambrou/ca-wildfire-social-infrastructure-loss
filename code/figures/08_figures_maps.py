#!/usr/bin/env python3
"""Figures 10-12: per-fire access maps paired with pre-fire baseline panels.
INPUT PATHS: edit the constants below to point to local copies of the raw
public inputs (see docs/README.md) and the verified dataset produced by the
pipeline (02/03 outputs)."""
import pandas as pd, numpy as np, geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import warnings; warnings.filterwarnings('ignore')

OUT = 'figures'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12})

g = gpd.read_file('access_desert_by_tract.gpkg').to_crs(3310)
g['FIPS'] = g['FIPS'].astype(str)
drops = pd.read_csv('data/access_drop_by_fire_tract.csv', dtype={'FIPS': str})

per = gpd.read_file('California_Historic_Fire_Perimeters.geojson')
per.columns = [c.upper() if c != 'geometry' else c for c in per.columns]
ycol = 'YEAR_' if 'YEAR_' in per.columns else 'YEAR'
per[ycol] = pd.to_numeric(per[ycol], errors='coerce')
per['area'] = per.geometry.to_crs(3310).area
per = per.sort_values('area', ascending=False)

F = pd.read_csv('statewide_FINAL.csv')
Fp = gpd.GeoDataFrame(F, geometry=gpd.points_from_xy(F['lon'], F['lat']), crs=4326).to_crs(3310)

n_li = F[(F['year'] >= 2018) & F['bucket_v'].isin(['complete_loss', 'impacted'])].groupby('fire').size()
n_li['Camp'] = n_li.get('Camp', 0) + 1  # Feather River functional closure

SPECS = [
    ('Camp', 2018, 'residential_elderly_disabled', 'residential', 'fig10_camp_residential_map.png', 'affected'),
    ('Eaton', 2025, 'residential_elderly_disabled', 'residential', 'fig11_eaton_residential_map.png', 'facilities'),
    ('Palisades', 2025, 'childcare_center', 'childcare', 'fig12_palisades_childcare_map.png', 'affected'),
]

for fire, year, cat, catlab, fname, frame in SPECS:
    dd = drops[(drops['fire'] == fire) & (drops['category'] == cat)].set_index('FIPS')
    gg = g.copy()
    gg['droppct'] = gg['FIPS'].map(dd['drop_pct']).fillna(0)
    gg['base'] = gg[f'acc_{cat}']

    pm = per[(per['FIRE_NAME'].str.upper() == fire.upper()) & (per[ycol] == year)].head(1).to_crs(3310)
    aff = gg[gg['droppct'] >= 0.5]

    fac = Fp[(Fp['fire'] == fire) & (Fp['category'] == cat) & Fp['lat'].notna()]
    if frame == 'facilities':
        fb = fac.total_bounds
        pb = pm.total_bounds
        bounds = [min(fb[0], pb[0]), min(fb[1], pb[1]), max(fb[2], pb[2]), max(fb[3], pb[3])]
        padx = (bounds[2] - bounds[0]) * 0.12; pady = (bounds[3] - bounds[1]) * 0.12
    else:
        bounds = np.array(aff.total_bounds if len(aff) else pm.total_bounds)
        pb = pm.total_bounds
        bounds = [min(bounds[0], pb[0]), min(bounds[1], pb[1]), max(bounds[2], pb[2]), max(bounds[3], pb[3])]
        padx = (bounds[2] - bounds[0]) * 0.12; pady = (bounds[3] - bounds[1]) * 0.12
    xlim = (bounds[0] - padx, bounds[2] + padx); ylim = (bounds[1] - pady, bounds[3] + pady)
    lost = fac[fac['bucket_v'] == 'complete_loss']
    imp = fac[fac['bucket_v'] == 'impacted']
    surv = fac[fac['bucket_v'] == 'no_damage']

    fig, axes = plt.subplots(1, 2, figsize=(13.6, 7.6))
    for ax in axes:
        gg.plot(ax=ax, color='#ECECEC', edgecolor='white', linewidth=0.3)
    # left: baseline
    vis = gg.cx[xlim[0]:xlim[1], ylim[0]:ylim[1]]
    vmax = np.nanpercentile(vis['base'], 98)
    gg.plot(ax=axes[0], column='base', cmap='Blues', vmin=0, vmax=vmax,
            edgecolor='white', linewidth=0.3, legend=True,
            legend_kwds={'label': f'pre-fire access ({catlab})', 'shrink': 0.75})
    pm.boundary.plot(ax=axes[0], color='black', linewidth=1.4)
    axes[0].set_title('Pre-fire baseline access', fontsize=14, fontweight='bold')
    # right: drop
    gg.plot(ax=axes[1], column='droppct', cmap='OrRd', vmin=0, vmax=100,
            edgecolor='white', linewidth=0.3, legend=True,
            legend_kwds={'label': '% access drop', 'shrink': 0.75})
    pm.boundary.plot(ax=axes[1], color='black', linewidth=1.4)
    ms = 2.0 if frame == 'facilities' else 1.0
    lost.plot(ax=axes[1], marker='^', color='#B01F2E', edgecolor='black', markersize=55*ms, zorder=5)
    imp.plot(ax=axes[1], marker='s', color='#F0943C', edgecolor='black', markersize=45*ms, zorder=5)
    surv.plot(ax=axes[1], marker='o', color='white', edgecolor='black', markersize=40*ms, zorder=5)
    axes[1].set_title('Post-fire access drop', fontsize=14, fontweight='bold')
    for ax in axes:
        ax.set_xlim(*xlim); ax.set_ylim(*ylim)
        ax.set_xticks([]); ax.set_yticks([])
        ax.set_xlabel(''); ax.set_ylabel('')
        for s in ax.spines.values(): s.set_visible(False)
    handles = [Line2D([], [], marker='^', color='#B01F2E', markeredgecolor='black', ls='', markersize=10, label='Lost'),
               Line2D([], [], marker='s', color='#F0943C', markeredgecolor='black', ls='', markersize=9, label='Impacted'),
               Line2D([], [], marker='o', color='white', markeredgecolor='black', ls='', markersize=9, label='Survived')]
    fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False, fontsize=12)
    counts = f'{len(lost)} destroyed' + (f', {len(imp)} damaged' if len(imp) else '') + (f', {len(surv)} verified surviving' if len(surv) else '')
    fig.suptitle(f'{fire} Fire ({year}) — tract {catlab} access: baseline and drop\n{counts} {catlab} facilities shown', fontsize=15)
    fig.tight_layout(rect=[0, 0.05, 1, 0.92])
    fig.savefig(f'{OUT}/{fname}', dpi=300)
    plt.close(fig)
    print(fname, 'done | affected tracts:', len(aff), '| markers L/I/S:', len(lost), len(imp), len(surv))
