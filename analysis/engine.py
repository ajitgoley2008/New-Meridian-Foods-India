"""Meridian Foods festival readiness engine.
Implements the fixed method in the Scoring and Risk Matrix Sheet and Policy sheet.
Outputs results.json used by all deliverables."""
import json, math, datetime as dt, calendar
import pandas as pd
import openpyxl

SRC = '/mnt/project-files/'
PACK = SRC + 'Festival War Room Data Pack 2026-09-21.xlsx'
X = pd.read_excel(PACK, sheet_name=None)
D = dt.date
AS_AT = D(2026, 9, 21)
AS_AT_TS = pd.Timestamp('2026-09-21 00:00')
WEEKS = list(range(26, 34))
W4 = [26, 27, 28, 29]

sku = X['SKU_Master']
FAM = dict(zip(sku.sku_code, sku.sku_family))
LIFE = dict(zip(sku.sku_code, sku.shelf_life_days_at_manufacture))
OLD2NEW = {r.previous_code: r.sku_code for r in sku.itertuples() if isinstance(r.previous_code, str)}
GFT = sku[sku.sku_code.str.startswith('GFT')]
GFT_RATIO = {r.parent_family_for_new_sku: r.incremental_forecast_ratio_of_parent for r in GFT.itertuples()}
LAUNCH = set(x.strip() for x in GFT.launch_depots.iloc[0].split(','))

cap7a = X['D7a_Depot_Capacity']
DEPOTS = list(cap7a.depot)
ZONE = dict(zip(cap7a.depot, cap7a.zone))
STATE = dict(zip(cap7a.depot, cap7a.state))
BAY = dict(zip(cap7a.depot, cap7a.usable_bay_capacity_cases))
LEASE = {r.depot: (pd.Timestamp(r.lease_expiry).date(), r.lease_renewal_status) for r in cap7a.itertuples()}

reg = []  # data validation register


def log(src, ref, orig, corr, reason, impact, typ):
    reg.append(dict(id=f'DV-{len(reg)+1:02d}', source=src, ref=ref, original=orig, corrected=corr,
                    reason=reason, impact=impact, type=typ))

# ---------------------------------------------------------------- forecast
d1 = X['D1_Demand_History'].copy()
d1['y'] = d1.month.str[:4]
d1['m'] = d1.month.str[5:].astype(int)
am = d1[d1.m.between(4, 8)]
gfp = am.pivot_table(index=['depot', 'sku_family'], columns='y', values='cases_000', aggfunc='sum')
GROWTH = (gfp['2026'] / gfp['2025']).to_dict()
mc = {(r.month, r.depot, r.sku_family): r.cases_000 * 1000 for r in d1.itertuples()}
FAMS_BY_DEPOT = {d: sorted(set(d1[d1.depot == d].sku_family)) for d in DEPOTS}

fc_base = {}  # (depot,fam,week) -> cases (base, no GFT)
fc_gft = {}
for dp in DEPOTS:
    for f in FAMS_BY_DEPOT[dp]:
        g = GROWTH[(dp, f)]
        for k in range(56):
            ly = D(2025, 9, 22) + dt.timedelta(days=k)
            key = (f'{ly.year}-{ly.month:02d}', dp, f)
            daily = mc[key] / calendar.monthrange(ly.year, ly.month)[1] * g
            w = 26 + k // 7
            fc_base[(dp, f, w)] = fc_base.get((dp, f, w), 0) + daily
        for w in WEEKS:
            inc = GFT_RATIO.get(f, 0) * fc_base[(dp, f, w)] if dp in LAUNCH else 0
            fc_gft[(dp, f, w)] = inc
FC = {k: fc_base[k] + fc_gft[k] for k in fc_base}

# ---------------------------------------------------------------- stock roll-forward
d3 = X['D3_Stock_Position'].copy()
d3 = d3.rename(columns={d3.columns[3]: 'sku_dup'})
assert (d3.sku_code == d3.sku_dup).all()
log('Data Pack / D3_Stock_Position', 'Column D header', 'Duplicate column "sku_code" (C and D)', 'Column D ignored',
    'Second sku_code column is an exact duplicate of column C on all 309 rows', 'None; no figure changed', 'Duplicated')
d3['snap'] = pd.to_datetime(d3.snapshot_date).dt.date
d3['elapsed'] = d3.snap.map(lambda s: (AS_AT - s).days)
d3['qty21'] = d3.qty_cases.astype(float)
d3['life21'] = d3.remaining_shelf_life_days_at_snapshot - d3.elapsed
d3['origin'] = 'Snapshot lot'
for (dp, s), grp in d3.groupby(['depot', 'sku_code']):
    i = grp.qty_cases.idxmax()
    sub = grp.loc[i, 'offtake_per_day_28d'] * grp.loc[i, 'elapsed']
    d3.loc[i, 'qty21'] = grp.loc[i, 'qty_cases'] - sub
    d3.loc[i, 'rolled'] = sub
    if d3.loc[i, 'qty21'] < 0:
        raise SystemExit('negative lot')
log('Data Pack / D3_Stock_Position', 'All 19 depots; snapshots 14 Sep (10 depots) and 19 Sep (9 depots)',
    'Stock as at snapshot date', 'Rolled forward to 21 Sep',
    'Snapshot rule: 28-day offtake x days elapsed (7 or 2) deducted from the largest lot of each SKU; shelf life reduced by days elapsed; GRNs after snapshot added',
    'Changes usable stock for C1, C3 and Stage 5 opening stock', 'Corrected')

d4b = X['D4b_Dispatch_Receipt_Log'].copy()
lanes = X['D6a_Lanes']
TRANSIT = {(r.source, r.depot): r.transit_hours for r in lanes.itertuples()}
caps = X['D6c_SKU_Line_Caps']
CAP = {(r.depot, r.sku_code): r.max_cases_per_sku_line_per_week for r in caps.itertuples()}
snapd = dict(zip(d3.depot, d3.snap))
grn_rows = []
intransit = {}
for r in d4b.itertuples():
    if pd.notna(r.grn_date):
        gd = pd.Timestamp(r.grn_date).date()
        if gd > snapd[r.depot] and gd <= AS_AT:
            age = (AS_AT - pd.Timestamp(r.dispatch_date).date()).days
            grn_rows.append(dict(depot=r.depot, sku_code=r.sku_code, lot_id=r.dispatch_id, qty21=float(r.grn_cases),
                                 life21=LIFE[r.sku_code] - age, origin='GRN after snapshot', stock_status='Available'))
        continue
    due = pd.Timestamp(f'{r.dispatch_date} {r.dispatch_time}') + pd.Timedelta(hours=TRANSIT[(r.source, r.depot)])
    cap = CAP[(r.depot, r.sku_code)]
    if r.dispatched_cases > cap:
        log('Data Pack / D4b_Dispatch_Receipt_Log', r.dispatch_id, f'{r.dispatched_cases} cases {r.sku_code} to {r.depot}, no GRN',
            'Excluded (quantity unknown)', f'Breaks hard limit: lane maximum {cap} cases per SKU line per week (D6c). Entry error; true quantity cannot be derived',
            f'Not counted as on hand or in transit for {r.depot} {FAM[r.sku_code]} (C1, Stage 5)', 'Corrected (excluded)')
    elif due <= AS_AT_TS:
        log('Data Pack / D4b_Dispatch_Receipt_Log', r.dispatch_id, f'{r.dispatched_cases} cases {r.sku_code} to {r.depot}, due {due:%d %b %H:%M}, no GRN',
            'Excluded until GRN logged', 'Received stock rule: stock is on hand only after GRN; transit time has passed so it is not "in transit not yet due". Receipt status unknown',
            f'Not counted for {r.depot} {FAM[r.sku_code]}; possible understatement of cover', 'Missing')
    else:
        intransit[(r.depot, FAM[r.sku_code])] = intransit.get((r.depot, FAM[r.sku_code]), 0) + r.dispatched_cases
log('Data Pack / D4b_Dispatch_Receipt_Log', f'{len(grn_rows)} GRN lines dated after the depot snapshot',
    'Receipts not in snapshot', 'Added to 21 Sep stock as separate lots',
    'Snapshot rule. D4b gives no remaining shelf life for received lots: assumed manufacture on dispatch date (shelf life at manufacture minus days since dispatch)',
    'Adds stock for C1/C3/Stage 5; shelf-life assumption does not change any usable quantity (all pass the days-to-sell test)', 'Provisional')

lots = pd.concat([d3[['depot', 'sku_code', 'lot_id', 'qty_cases', 'qty21', 'life21', 'stock_status', 'offtake_per_day_28d', 'snap', 'origin', 'comment']],
                  pd.DataFrame(grn_rows)], ignore_index=True)
OFFT = d3.groupby(['depot', 'sku_code']).offtake_per_day_28d.first().to_dict()
lots['offtake'] = [OFFT.get((a, b), float('nan')) for a, b in zip(lots.depot, lots.sku_code)]
lots['family'] = lots.sku_code.map(FAM)


def usable(r):
    if r.stock_status != 'Available':
        return 0.0, 'QC hold: not available'
    if r.life21 <= 14:
        return 0.0, '14 days or less shelf life: not usable'
    dts = r.qty21 / r.offtake
    if dts > r.life21 - 7:
        return min(r.qty21, r.offtake * (r.life21 - 7)), 'At risk of expiry: partly usable'
    return r.qty21, 'Usable'
u = lots.apply(lambda r: usable(r), axis=1)
lots['usable'] = [a for a, b in u]
lots['usable_note'] = [b for a, b in u]
lots['days_to_sell'] = lots.qty21 / lots.offtake
for r in lots[lots.usable_note != 'Usable'].itertuples():
    log('Data Pack / D3_Stock_Position', f'{r.lot_id} {r.depot} {r.sku_code}', f'{r.qty21:,.0f} cases at 21 Sep, {r.life21:.0f} days life left',
        f'{r.usable:,.0f} usable', r.usable_note + (f' (days to sell {r.days_to_sell:.1f} vs life-7 = {r.life21-7:.0f})' if r.stock_status == 'Available' else ''),
        f'Reduces {r.family} usable stock at {r.depot} by {r.qty21-r.usable:,.0f} cases (C1, Stage 5)', 'Corrected')
lu = lots[lots.comment.fillna('').str.contains('Dispatch paused')]
for r in lu.itertuples():
    log('Data Pack / D3_Stock_Position', f'{r.lot_id} {r.depot} {r.sku_code}', '7-day offtake 75.8/day (dispatch paused 18-19 Sep, closures 15-16 Sep)',
        'Kept; 28-day offtake 168.4/day used', 'Offtake rule: 28-day rate used; last 7 days contain closure/pause days (D2b)', 'No change to rule-based figures; 7-day rate understates demand', 'Flagged')
USABLE = lots.groupby(['depot', 'family']).usable.sum().to_dict()
PHYS = lots.groupby(['depot', 'family']).qty21.sum().to_dict()

# ---------------------------------------------------------------- inbound plan
d4 = X['D4_Inbound_Plan'].copy()
d4['sku'] = d4.sku_code.map(lambda s: OLD2NEW.get(s, s))
nmap = (d4.sku != d4.sku_code).sum()
log('Data Pack / D4_Inbound_Plan', f'{nmap} lines with previous SKU codes (AT-10K-01, RC-10K-01, SFO-1L-07, GNO-1L-02, SN-100G-A, RM-500G-03)',
    'Old codes', 'Mapped to current codes via SKU master', 'Mapping rule: SKU codes reconciled through the SKU master; pack sizes kept distinct',
    'Inbound for Bengaluru and Hyderabad (old codes) now counted against the right SKU/family', 'Corrected')
d4['family'] = d4.sku.map(FAM)
k = ['depot', 'source', 'sku', 'ship_week']
d4['latest'] = d4.groupby(k).issue_date.transform('max')
sup = d4[d4.issue_date != d4.latest]
log('Data Pack / D4_Inbound_Plan', f'{len(sup)} version A lines (issued 7 Sep) superseded by version B (14 Sep) for weeks 28-29 at Bengaluru, Hyderabad, Indore, Lucknow, Patna, Surat',
    f'{int(sup.qty_cases.sum()):,} cases (version A)', f'{int(d4[(d4.issue_date==d4.latest)&d4.set_index(k).index.isin(sup.set_index(k).index)].qty_cases.sum()):,} cases (version B)',
    'Latest version rule: latest issue date prevails; the 5 version A lines for Surat week 31 have no later version and stand',
    'Avoids double counting inbound in C1, C2, C3 and Stage 5', 'Duplicated')
d4 = d4[d4.issue_date == d4.latest].copy()
d4['cap'] = [CAP[(a, b)] for a, b in zip(d4.depot, d4.sku)]
d4['entry_error'] = d4.qty_cases > d4.cap
for r in d4[d4.entry_error].itertuples():
    log('Data Pack / D4_Inbound_Plan', f'{r.source} to {r.depot} {r.sku} week {r.ship_week} ({r.status})', f'{r.qty_cases:,} cases',
        'Excluded (quantity unknown)', f'Breaks hard limit: lane maximum {r.cap:,} cases per SKU line per week (D6c); cannot physically move. Not derivable as a running total',
        f'{r.depot} Edible oil confirmed inbound week {r.ship_week} reduced by {r.qty_cases:,}: C1, C2 and C3 for {r.depot} are provisional until the plan line is re-issued', 'Corrected (excluded)')
d4 = d4[~d4.entry_error].copy()
plants = X['D5a_Plants']
OTIF = dict(zip(plants.plant, plants.on_time_in_full_8wk_pct))
d5b = X['D5b_Plant_Weekly_Capacity']
MAINT = set((r.plant, r.week) for r in d5b.itertuples() if r.maintenance != 'No')
d4['maint'] = [(s, w) in MAINT for s, w in zip(d4.source, d4.ship_week)]
d4['otif_ok'] = d4.source.map(lambda s: OTIF[s] >= 80)
d4['reliable'] = (d4.status == 'Confirmed') & d4.otif_ok & ~d4.maint
pm = d4[d4.maint]
log('Data Pack / D4_Inbound_Plan', f'{len(pm)} Pithampur lines shipping in week 29 (maintenance shutdown 12-18 Oct)',
    f'{int(pm.qty_cases.sum()):,} cases ({int(pm[pm.status=="Confirmed"].qty_cases.sum()):,} Confirmed)', 'Kept; flagged unreliable',
    'Data check rule: plan line in a plant maintenance week is a supply risk, not an entry error; D5b shows zero Pithampur capacity in week 29',
    'Counted as unreliable in C2; kept in C1 per the C1 definition; excluded from the capacity-respecting Stage 5 projection', 'Flagged')
cp2 = d4[d4.source == 'Contract packer CP-2']
log('Data Pack / D5a_Plants', 'Contract packer CP-2 (Atta to Patna, Varanasi)', '8-week OTIF 62%', 'Kept; lines unreliable for C2',
    'C2 rule: source OTIF must be 80% or more. E06 (CP-2 says capacity is available) is narrative and does not override',
    f'{int(cp2[(cp2.ship_week<=29)].qty_cases.sum()):,} cases weeks 26-29 count as unreliable in C2 at Patna and Varanasi', 'Flagged')

# chilled capacity per week
CHILL_CAP = {('Bengaluru', w): 600 for w in WEEKS}
for w in WEEKS:
    CHILL_CAP[('Nashik', w)] = 2000 if w <= 29 else 2600


def _unused_inbound(dp, fam, w, which):
    s = d4[(d4.depot == dp) & (d4.family == fam) & (d4.ship_week == w)]
    if which == 'confirmed':
        s = s[s.status == 'Confirmed']
    elif which == 'reliable_cap':  # confirmed, producible (no maintenance)
        s = s[(s.status == 'Confirmed') & ~s.maint]
    elif which == 'all_cap':
        s = s[~s.maint]
    q = float(s.qty_cases.sum())
    if fam == 'Chilled' and (dp, w) in CHILL_CAP:
        q = min(q, CHILL_CAP[(dp, w)])
    return q
ch = d4[(d4.family == 'Chilled') & (d4.status == 'Confirmed')].groupby(['depot', 'ship_week']).qty_cases.sum()
for (dp, w), q in ch.items():
    if q > CHILL_CAP[(dp, w)]:
        log('Data Pack / D4_Inbound_Plan + D7a', f'{dp} chilled confirmed inbound week {w}', f'{q:,} cases', f'{CHILL_CAP[(dp,w)]:,} receivable',
            f'Policy s7 / D7a: chilled capacity {CHILL_CAP[(dp,w)]:,} cases a week (chiller 2 derated until week 29); cases beyond are rejected at the bay (E03 consistent)',
            f'{q-CHILL_CAP[(dp,w)]:,.0f} chilled cases cannot be received; C1 and Stage 5 use the receivable figure', 'Corrected')

# ---------------------------------------------------------------- loaders
d8a = X['D8a_Loaders_Weekly'].copy()
d8b = X['D8b_Agency_and_Headcount']
AG = {r.depot: r for r in d8b.itertuples()}
mys = d8a[d8a.depot == 'Mysuru'].sort_values('week')
orig = list(mys.loaders_committed)
diffs = [orig[0]] + [orig[i] - orig[i - 1] for i in range(1, len(orig))]
d8a.loc[mys.index, 'loaders_committed'] = diffs
log('Data Pack / D8a_Loaders_Weekly', 'Mysuru loaders_committed weeks 26-33', ', '.join(map(str, orig)), ', '.join(map(str, diffs)),
    'Arithmetic cross-check: a running total entered as weekly figures (rises by exactly 16 each week); weeks 28-33 exceed headcount available of 43 (D8b)',
    'Mysuru C4 falls from an overstated ratio to 1.00 x 71% agency fill = 0.71 (score 0)', 'Corrected')
d8a['reliable_committed'] = d8a.loaders_committed.astype(float)
for dp, a in AG.items():
    end = pd.Timestamp(a.contract_end).date()
    if a.renewal_status != 'Signed' and end < D(2026, 11, 15):
        mask = (d8a.depot == dp) & (d8a.week.map(lambda w: D(2026, 9, 21) + dt.timedelta(days=(w - 26) * 7)) > end)
        d8a.loc[mask, 'reliable_committed'] = 0.0
        log('Data Pack / D8b_Agency_and_Headcount', f'{dp}: {a.agency} contract ends {end:%d %b %Y}, renewal {a.renewal_status}',
            f'Committed loaders weeks 31-33: {", ".join(str(int(x)) for x in d8a[mask].loaders_committed)}', '0 relied upon',
            'Policy s6: a commitment cannot be relied on beyond contract end unless renewal is signed. E04 (agency expects to renew) is narrative and does not override',
            f'{dp} C4 reduced; C5 loses 20 points', 'Corrected')

# ---------------------------------------------------------------- tracker
tw = openpyxl.load_workbook(SRC + 'Q2 FY27 Service Tracker 2026-08-30.xlsx')['Q2 Service Tracker']
FILL = {}
MTV = {}
for r in range(5, 24):
    FILL[tw.cell(r, 1).value] = tw.cell(r, 4).value / tw.cell(r, 3).value * 100
    MTV[tw.cell(r, 1).value] = tw.cell(r, 6).value

# ---------------------------------------------------------------- scoring


def band_c1(x):
    return 100 if x >= 1.10 else 80 if x >= 1.00 else 60 if x >= 0.90 else 40 if x >= 0.80 else 0


def band_c2(p):
    return 100 if p >= 90 else 70 if p >= 75 else 40 if p >= 60 else 0


def band_c3(p):
    return 100 if p <= 85 else 70 if p <= 95 else 40 if p <= 100 else 0


def band_c4(x):
    return 100 if x >= 1.00 else 70 if x >= 0.90 else 40 if x >= 0.80 else 0


def band_c6(f):
    return 100 if f >= 95 else 60 if f >= 93 else 20

W = dict(C1=0.30, C2=0.20, C3=0.15, C4=0.20, C5=0.10, C6=0.05)
EXTRA_LINES = []  # sensitivity: list of dicts like d4 rows


def lines():
    if EXTRA_LINES:
        return pd.concat([d4, pd.DataFrame(EXTRA_LINES)], ignore_index=True)
    return d4


def score_depot(dp, opt=None):
    opt = opt or {}
    L = lines()
    fams = FAMS_BY_DEPOT[dp]

    def inb(f, w, which):
        s = L[(L.depot == dp) & (L.family == f) & (L.ship_week == w)]
        if which == 'confirmed':
            s = s[s.status == 'Confirmed']
            if opt.get('c1_excl_maint'):
                s = s[~s.maint]
        q = float(s.qty_cases.sum())
        if f == 'Chilled' and (dp, w) in CHILL_CAP:
            q = min(q, CHILL_CAP[(dp, w)])
        return q
    num_w = den_w = 0
    frows = []
    for f in fams:
        fc4 = sum(FC[(dp, f, w)] for w in W4)
        us = USABLE.get((dp, f), 0)
        it = intransit.get((dp, f), 0)
        cin = sum(inb(f, w, 'confirmed') for w in W4)
        ratio = (us + it + cin) / fc4
        sc = band_c1(ratio)
        frows.append(dict(depot=dp, family=f, usable=us, physical=PHYS.get((dp, f), 0), in_transit=it, confirmed_in_26_29=cin,
                          forecast_26_29=fc4, forecast_gft_26_29=sum(fc_gft[(dp, f, w)] for w in W4), ratio=ratio, score=sc,
                          growth=GROWTH[(dp, f)]))
        num_w += sc * fc4
        den_w += fc4
    c1 = num_w / den_w
    s = L[(L.depot == dp) & L.ship_week.isin(W4)]
    planned = s.qty_cases.sum()
    rel = s[s.reliable].qty_cases.sum()
    c2p = rel / planned * 100
    c2 = band_c2(c2p)
    lvl = sum(USABLE.get((dp, f), 0) for f in fams)
    peak = 0
    peak_w = None
    for w in WEEKS:
        inbw = sum(inb(f, w, 'all') for f in fams)
        dem = sum(FC[(dp, f, w)] for f in fams)
        if lvl + inbw > peak:
            peak, peak_w = lvl + inbw, w
        lvl = max(0.0, lvl + inbw - dem)
    c3p = peak / BAY[dp] * 100
    c3 = band_c3(c3p)
    a = d8a[d8a.depot == dp].sort_values('week')
    col = 'loaders_committed' if opt.get('c4_no_contract_rule') else 'reliable_committed'
    ratios = list(a[col] / a.loaders_required)
    ag = AG[dp]
    c4x = sum(ratios) / len(ratios) * ag.agency_fill_rate_8wk_pct / 100
    c4 = band_c4(c4x)
    ded = []
    c5 = 100
    lane_max = max(TRANSIT[(s_, d_)] for (s_, d_) in TRANSIT if d_ == dp)
    le, ls = LEASE[dp]
    lease_cap = le < D(2026, 11, 30)
    if lease_cap and opt.get('c5_cap_first'):
        c5 = 40
    if lane_max > 48:
        c5 -= 20
        ded.append(f'Lane transit {lane_max}h > 48h: -20')
    end = pd.Timestamp(ag.contract_end).date()
    if end < D(2026, 11, 15) and ag.renewal_status != 'Signed':
        c5 -= 20
        ded.append(f'Agency contract ends {end:%d %b %Y}, renewal not signed: -20')
    if lease_cap:
        c5 = min(c5, 40)
        ded.append(f'Lease expires {le:%d %b %Y} ({ls}): capped at 40')
    c5 = max(0, c5)
    fr = FILL[dp]
    c6 = band_c6(fr)
    comps = dict(C1=c1, C2=c2, C3=c3, C4=c4, C5=c5, C6=c6)
    total = sum(comps[c] * W[c] for c in W)
    zeros = [c for c in comps if comps[c] == 0]
    rag0 = 'Green' if total >= 80 else 'Amber' if total >= 60 else 'Red'
    rag = rag0
    override = ''
    if len(zeros) >= 2:
        rag = 'Red'
        override = f'{len(zeros)} zero components ({", ".join(zeros)}): Red'
    elif len(zeros) == 1 and rag0 == 'Green':
        rag = 'Amber'
        override = f'One zero component ({zeros[0]}): capped at Amber'
    elif len(zeros) == 1:
        override = f'One zero component ({zeros[0]}): Amber cap applies; score already {rag0}'
    fc8 = sum(FC[(dp, f, w)] for f in fams for w in WEEKS)
    rec = dict(depot=dp, zone=ZONE[dp], state=STATE[dp], C1=c1, C2=c2, C2_pct=c2p, C2_planned=planned, C2_reliable=rel,
               C3=c3, C3_pct=c3p, C3_peak=peak, C3_peak_week=peak_w, bay=BAY[dp], C4=c4, C4_ratio=c4x,
               C4_avg_cover=sum(ratios) / len(ratios), agency=ag.agency, agency_fill=ag.agency_fill_rate_8wk_pct,
               C5=c5, C5_notes='; '.join(ded) or 'No deduction', lane_max=lane_max, C6=c6, fill_rate=fr,
               total=total, rag_pre=rag0, rag=rag, override=override, zeros=zeros, forecast_26_33=fc8,
               forecast_26_29=sum(FC[(dp, f, w)] for f in fams for w in W4))
    return rec, frows


def flows(dp, basis, extra=None):
    """Weekly projection by family. basis: confirmed_cap | all_cap | all_plan. extra: {(fam,week):cases}"""
    out = []
    for f in FAMS_BY_DEPOT[dp]:
        op = USABLE.get((dp, f), 0) + intransit.get((dp, f), 0)
        cum = 0
        for i, w in enumerate(WEEKS):
            s = d4[(d4.depot == dp) & (d4.family == f) & (d4.ship_week == w)]
            excl = 0.0
            if basis == 'confirmed_cap':
                s = s[s.status == 'Confirmed']
            if basis in ('confirmed_cap', 'all_cap'):
                excl = float(s[s.maint].qty_cases.sum())
                s = s[~s.maint]
            rc = float(s.qty_cases.sum())
            chill_rej = 0.0
            if f == 'Chilled' and (dp, w) in CHILL_CAP and rc > CHILL_CAP[(dp, w)]:
                chill_rej = rc - CHILL_CAP[(dp, w)]
                rc = CHILL_CAP[(dp, w)]
            add = (extra or {}).get((f, w), 0)
            rc += add
            dem = FC[(dp, f, w)]
            avail = op + rc
            short = max(0.0, dem - avail)
            close = max(0.0, avail - dem)
            nxt = FC[(dp, f, WEEKS[i + 1])] if i < 7 else dem
            cum += short
            out.append(dict(depot=dp, zone=ZONE[dp], family=f, basis=basis, week=w, opening=op, receipts=rc, extra=add,
                            excluded_maint=excl, chilled_rejected=chill_rej, forecast=dem, forecast_gft=fc_gft[(dp, f, w)],
                            available=avail, closing=close, shortage=short, cover_days=close / (nxt / 7),
                            cover_ratio=avail / dem, cum_shortage=cum))
            op = close
    return out


scores = []
fam_rows = []
weekly = []
for dp in DEPOTS:
    rec, fr_ = score_depot(dp)
    scores.append(rec)
    fam_rows += fr_
    for b in ('confirmed_cap', 'all_cap', 'all_plan'):
        weekly += flows(dp, b)

S = pd.DataFrame(scores)
FR = pd.DataFrame(fam_rows)
WK = pd.DataFrame(weekly)


def wavg(df):
    return (df.total * df.forecast_26_33).sum() / df.forecast_26_33.sum()
zone = {z: dict(score=wavg(g), forecast=g.forecast_26_33.sum(), simple=g.total.mean(), n=len(g),
                green=int((g.rag == 'Green').sum()), amber=int((g.rag == 'Amber').sum()), red=int((g.rag == 'Red').sum()))
        for z, g in S.groupby('zone')}
network = dict(score=wavg(S), simple=S.total.mean(), forecast=S.forecast_26_33.sum(),
               green=int((S.rag == 'Green').sum()), amber=int((S.rag == 'Amber').sum()), red=int((S.rag == 'Red').sum()))

# plant & lane capacity checks (all planned latest)
pl = d4.groupby(['source', 'family', 'ship_week']).qty_cases.sum()
capd = {(r.plant, r.sku_family, r.week): r.capacity_cases for r in d5b.itertuples()}
plant_checks = []
for (src, f, w), q in pl.items():
    c = capd.get((src, f, w))
    plant_checks.append(dict(source=src, family=f, week=int(w), planned=float(q), capacity=c, util=(q / c * 100) if c else None,
                             confirmed=float(d4[(d4.source == src) & (d4.family == f) & (d4.ship_week == w) & (d4.status == 'Confirmed')].qty_cases.sum())))
LANECAP = {(r.source, r.depot): r.weekly_lane_capacity_cases for r in lanes.itertuples()}
ln = d4.groupby(['source', 'depot', 'ship_week']).qty_cases.sum()
lane_checks = [dict(source=s_, depot=d_, week=int(w), planned=float(q), capacity=LANECAP[(s_, d_)], util=q / LANECAP[(s_, d_)] * 100)
               for (s_, d_, w), q in ln.items()]

out = dict(scores=S.to_dict('records'), families=FR.to_dict('records'), weekly=WK.to_dict('records'), zone=zone, network=network,
           register=reg, lots=lots.assign(snap=lots.snap.astype(str)).to_dict('records'), plant_checks=plant_checks, lane_checks=lane_checks,
           growth={f'{a}|{b}': v for (a, b), v in GROWTH.items()}, fill=FILL, mtv=MTV,
           forecast={f'{a}|{b}|{c}': v for (a, b, c), v in FC.items()}, forecast_gft={f'{a}|{b}|{c}': v for (a, b, c), v in fc_gft.items()},
           inbound_lines=d4.assign(maint=d4.maint.astype(bool), reliable=d4.reliable.astype(bool), otif_ok=d4.otif_ok.astype(bool)).drop(columns=['entry_error']).to_dict('records'),
           loaders=d8a.to_dict('records'))
json.dump(out, open('/tmp/work/results.json', 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o), indent=1)
if __name__ == '__main__':
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 40)
    print(S[['depot', 'zone', 'C1', 'C2', 'C2_pct', 'C3', 'C3_pct', 'C4', 'C4_ratio', 'C5', 'C6', 'fill_rate', 'total', 'rag_pre', 'rag', 'override']].round(2).to_string())
    print(zone)
    print(network)
    print(len(reg), 'register entries')
