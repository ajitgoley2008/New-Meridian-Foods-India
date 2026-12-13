"""Stage 4 sensitivities, Stage 5 requirements, Stage 6 risks and actions. Writes model.json."""
import json
import pandas as pd
import engine as E

S = pd.DataFrame(E.scores)
WK = pd.DataFrame(E.weekly)
REAL = {'Atta': 1216, 'Chilled': 1768, 'Edible oil': 1945, 'Ready mix and culinary': 1338, 'Rice': 1399, 'Snacking': 1459}

# ---------------------------------------------------------------- sensitivities
sens = []


def run(label, opt=None, extra=None, depots=None):
    E.EXTRA_LINES = extra or []
    rows = []
    for dp in depots or E.DEPOTS:
        rec, _ = E.score_depot(dp, opt)
        base = S[S.depot == dp].iloc[0]
        rows.append(dict(scenario=label, depot=dp, base_total=base.total, base_rag=base.rag, total=rec['total'], rag=rec['rag'],
                         changed=rec['rag'] != base.rag))
    E.EXTRA_LINES = []
    return rows
pl = E.X['D4_Inbound_Plan']
err = pl[(pl.depot == 'Patna') & (pl.sku_code == 'OIL-SF-1L') & (pl.ship_week == 27)].iloc[0]
line = dict(plan_version='B', issue_date='2026-09-14', ship_week=27, ship_date='2026-09-30', source='Pithampur', depot='Patna', sku_code='OIL-SF-1L',
            sku='OIL-SF-1L', family='Edible oil', status='Confirmed', maint=False, otif_ok=True, reliable=True)
sens += run('Patna oil line counted at lane max 1,910', extra=[dict(line, qty_cases=1910)], depots=['Patna'])
sens += run('Patna oil line counted as entered 5,200', extra=[dict(line, qty_cases=5200)], depots=['Patna'])
sens += run('C5 lease cap applied before deductions', opt={'c5_cap_first': True}, depots=['Varanasi', 'Mysuru'])
sens += run('C1 excludes Pithampur week-29 Confirmed lines', opt={'c1_excl_maint': True}, depots=['Jaipur', 'Lucknow', 'Patna', 'Varanasi', 'Indore', 'Surat'])
sens += run('C4 relies on Sahyog commitments after 25 Oct (E04)', opt={'c4_no_contract_rule': True}, depots=['Raipur', 'Patna', 'Varanasi'])
# boundary cases
bounds = []
for r in E.FR.itertuples() if hasattr(E, 'FR') else pd.DataFrame(E.fam_rows).itertuples():
    for t in (0.8, 0.9, 1.0, 1.1):
        if abs(r.ratio - t) < 0.005:
            bounds.append(dict(depot=r.depot, item=f'C1 {r.family}', value=round(r.ratio, 4), threshold=t))
for r in S.itertuples():
    if abs(r.C4_ratio - 1.0) < 0.005 or abs(r.C4_ratio - 0.9) < 0.005:
        bounds.append(dict(depot=r.depot, item='C4 ratio', value=round(r.C4_ratio, 4), threshold=1.0 if r.C4_ratio > 0.95 else 0.9))
    for t in (85, 95, 100):
        if abs(r.C3_pct - t) < 0.5:
            bounds.append(dict(depot=r.depot, item='C3 peak %', value=round(r.C3_pct, 2), threshold=t))
    if abs(r.total - 80) < 1.5 or abs(r.total - 60) < 1.5:
        bounds.append(dict(depot=r.depot, item='Total score', value=round(r.total, 2), threshold=80 if r.total > 70 else 60))

# ---------------------------------------------------------------- stage 5 summaries
def summary(basis):
    w = WK[WK.basis == basis]
    g = w.groupby('depot').agg(forecast=('forecast', 'sum'), shortage=('shortage', 'sum'), receipts=('receipts', 'sum'))
    g['pct'] = g.shortage / g.forecast * 100
    sw = w[w.shortage > 0.5].groupby('depot').week.min()
    g['first_week'] = sw
    fam = w[w.shortage > 0.5].groupby('depot').family.apply(lambda s: ', '.join(sorted(set(s))))
    g['families'] = fam
    w2 = w.assign(sales=w.shortage * w.family.map(REAL))
    g['sales_lakh'] = w2.groupby('depot').sales.sum() / 1e5
    return g.reset_index()
sum_conf = summary('confirmed_cap')
sum_all = summary('all_cap')
sum_plan = summary('all_plan')

# excess: closing cover > 28 days at week 33 under all_cap
w33 = WK[(WK.basis == 'all_cap') & (WK.week == 33)]
excess = w33[w33.cover_days > 28][['depot', 'family', 'closing', 'cover_days']]

# ---------------------------------------------------------------- risks
def lvl_l(p):
    return 1 if p < 1 else 2 if p < 3 else 3 if p <= 6 else 4 if p <= 10 else 5


def lvl_s(r):
    return 1 if r < 5 else 2 if r < 25 else 3 if r <= 75 else 4 if r <= 150 else 5


def band(x):
    return 'Low' if x <= 5 else 'Medium' if x <= 11 else 'High' if x <= 19 else 'Critical'
LIK = {1: 'Rare', 2: 'Unlikely', 3: 'Possible', 4: 'Likely', 5: 'Almost certain'}
IMP = {1: 'Minor', 2: 'Moderate', 3: 'Serious', 4: 'Major', 5: 'Severe'}
A = sum_all.set_index('depot')
P = sum_plan.set_index('depot')
fc = S.set_index('depot').forecast_26_33
pith = ['Jaipur', 'Lucknow', 'Patna', 'Varanasi', 'Indore', 'Surat']
pith_extra = (A.loc[pith].shortage.sum() - P.loc[pith].shortage.sum())
w_all = WK[WK.basis == 'all_cap'].assign(sales=lambda d: d.shortage * d.family.map(REAL))
w_plan = WK[WK.basis == 'all_plan'].assign(sales=lambda d: d.shortage * d.family.map(REAL))
pith_sales = (w_all[w_all.depot.isin(pith)].sales.sum() - w_plan[w_plan.depot.isin(pith)].sales.sum()) / 1e5
nk = WK[(WK.basis == 'all_cap') & (WK.depot == 'Nashik') & (WK.family == 'Chilled')]
nk_rej = WK[(WK.basis == 'all_cap') & (WK.depot == 'Nashik') & (WK.family == 'Chilled')].chilled_rejected.sum()
nk_short = nk.shortage.sum()
nk_fc = nk.forecast.sum()
sah = ['Patna', 'Varanasi', 'Raipur']
fcw = pd.DataFrame([dict(depot=k.split('|')[0], family=k.split('|')[1], week=int(k.split('|')[2]), fc=v) for k, v in
                    {f'{a}|{b}|{c}': v for (a, b, c), v in E.FC.items()}.items()])
sah_cases = fcw[fcw.depot.isin(sah) & (fcw.week >= 31)].fc.sum()
sah_sales = (fcw[fcw.depot.isin(sah) & (fcw.week >= 31)].assign(s=lambda d: d.fc * d.family.map(REAL)).s.sum()) / 1e5
lease_dep = ['Varanasi', 'Mysuru']
lease_cases = fcw[fcw.depot.isin(lease_dep) & (fcw.week >= 27)].fc.sum()
lease_sales = fcw[fcw.depot.isin(lease_dep) & (fcw.week >= 27)].assign(s=lambda d: d.fc * d.family.map(REAL)).s.sum() / 1e5
ov_var = S.set_index('depot').loc['Varanasi', 'C3_peak'] - E.BAY['Varanasi']
mt_below = {d: E.MTV[d] for d in E.DEPOTS if E.FILL[d] < 95}
rebate = sum(mt_below.values()) * 0.015

risks = []


def add_risk(key, desc, cat, where, L, lik_reason, pct, sales, mitig, owner, basis):
    il = max(lvl_l(pct) if pct is not None else 0, lvl_s(sales) if sales is not None else 0)
    risks.append(dict(key=key, desc=desc, category=cat, where=where, L=L, likelihood=f'{LIK[L]} ({L})', lik_reason=lik_reason,
                      pct=pct, sales=sales, I=il, impact=f'{IMP[il]} ({il})', rating=L * il, band=band(L * il),
                      mitigation=mitig, owner=owner, basis=basis))
add_risk('R01', 'Varanasi stock shortfall through the peak (weeks 28-31). C1 = 0 on every family; short even if every tentative line is confirmed.',
         'Inventory', 'Varanasi', 5, 'C1 cover ratio 0.67-0.80 on all families; projected shortfall from week 28 on the full current plan',
         A.loc['Varanasi', 'pct'], A.loc['Varanasi', 'sales_lakh'],
         'A01 extra Pithampur supply weeks 28-31, staged via Lucknow (A07); A05 lease decision', 'Head of Plant Operations (Meera Iyer)',
         f"{A.loc['Varanasi','shortage']:,.0f} cases short of {A.loc['Varanasi','forecast']:,.0f} forecast (weeks 26-33, full plan)")
add_risk('R02', 'Patna supply shortfall: Atta source CP-2 has 62% OTIF, C2 = 0, weeks 28-31 short; depot manager says stock is fine (E01) but figures disagree.',
         'Supply', 'Patna; Contract packer CP-2', 5, 'C2 51.7% reliable inbound; shortfall from week 28 on full plan',
         A.loc['Patna', 'pct'], A.loc['Patna', 'sales_lakh'],
         'A02 extra Pithampur supply weeks 28-31 incl. Atta; A08 Patna bay; A10 loaders; A14 fix oil line; weekly review by RSM North', 'Head of Plant Operations (Meera Iyer)',
         f"{A.loc['Patna','shortage']:,.0f} cases short of {A.loc['Patna','forecast']:,.0f} forecast (full plan)")
add_risk('R03', 'Pithampur planned shutdown in week 29 (12-18 Oct) removes all Pithampur dispatch to six depots in the week before the peak.',
         'Supply', 'Pithampur; Jaipur, Lucknow, Patna, Varanasi, Indore, Surat', 5, 'Planned shutdown in D5a/D5b: capacity zero in week 29',
         pith_extra / fc.loc[pith].sum() * 100, pith_sales,
         'A03 re-phase week-29 Pithampur loads into weeks 27-28 within bay headroom; A07 Lucknow staging', 'Plant head, Pithampur (Vikram Joshi)',
         f'{pith_extra:,.0f} additional cases short at the six depots if week-29 loads are not re-phased')
add_risk('R05', 'Varanasi and Mysuru leases expire 30 Sep 2026, renewal under negotiation; no temporary bay or loader contract can run past expiry.',
         'Lease and compliance', 'Varanasi, Mysuru', 3, 'Renewal under negotiation 9 days before expiry; outcome not evidenced either way',
         lease_cases / fc.loc[lease_dep].sum() * 100, lease_sales,
         'A05 signed renewal or dated exit plan by 28 Sep, with Bengaluru cover for Mysuru parties; A15 and REQ-01 held until signed', 'National Head of Distribution',
         f'{lease_cases:,.0f} forecast cases weeks 27-33 depend on the two sites')
add_risk('R06', 'Sahyog Manpower contract (Patna, Varanasi, Raipur) ends 25 Oct with renewal unsigned; loader commitments for weeks 31-33 cannot be relied on.',
         'Labour', 'Patna, Varanasi, Raipur', 3, 'Renewal under negotiation; agency email (E04) is not a signed renewal',
         sah_cases / fc.loc[sah].sum() * 100, sah_sales,
         'A06 signed renewal by 9 Oct; A10 Patna crew, A13 Raipur overtime, A15 Varanasi crew', 'Head of Supply Chain (Rohan Deshpande)',
         f'{sah_cases:,.0f} forecast cases in weeks 31-33 at the three depots')
add_risk('R04', 'East zone shortfall: Guwahati on a 72-hour lane (C5 -20) and Bhubaneswar both run short in weeks 29-31.',
         'Transport', 'Guwahati, Bhubaneswar; Contract packer CP-3', 4, 'Both depots short on the full plan from week 29; lane above 48h',
         (A.loc['Guwahati', 'shortage'] + A.loc['Bhubaneswar', 'shortage']) / fc.loc[['Guwahati', 'Bhubaneswar']].sum() * 100,
         A.loc['Guwahati', 'sales_lakh'] + A.loc['Bhubaneswar', 'sales_lakh'],
         'A11 Guwahati express safety stock; A09 Bhubaneswar temporary bay; A04 confirm CP-3 tentative lines', 'Regional sales manager, East (Sourav Dutta)',
         f"{A.loc['Guwahati','shortage']+A.loc['Bhubaneswar','shortage']:,.0f} cases short (full plan)")
add_risk('R09', 'Bay congestion: Varanasi projected peak 108% of bay, Lucknow 99% (dispatch already paused 18-19 Sep), Patna 97%.',
         'Warehouse capacity', 'Varanasi, Lucknow, Patna', 5, 'Projection exceeds Varanasi bay; Lucknow paused dispatch twice in September',
         ov_var / fc.loc['Varanasi'] * 100, ov_var * 1450 / 1e5,
         'A07 Lucknow temporary bay and staging; A08 Patna bay; Varanasi deliveries weekly, not front-loaded', 'Regional sales manager, North (Kunal Sharma)',
         f'{ov_var:,.0f} cases above Varanasi bay capacity at peak (sales at average Rs 1,450/case)')
add_risk('R08', 'Nashik chiller 2 derated: chilled receipts capped at 2,000 cases a week to week 29; confirmed week-29 chilled load exceeds it.',
         'Cold chain and quality', 'Nashik; Ranjangaon', 4, 'Chiller tripped on 22 and 29 Aug; derating confirmed by D7a and E03',
         (nk_rej) / nk_fc * 100, nk_rej * 1768 / 1e5,
         'A12 reefer van hire; Ranjangaon re-phases 720 week-29 chilled cases (400 to week 28, 320 to week 30)', 'Regional sales manager, West (Pooja Bhatt)',
         f'{nk_rej:,.0f} confirmed chilled cases rejected at the bay vs {nk_fc:,.0f} chilled forecast')
add_risk('R10', 'Modern trade rebate: 11 depots below 95% Q2 fill rate to 30 Aug; quarter closes 30 Sep.',
         'Customer and commercial', '11 depots below 95%', 5, 'Quarter-to-date fill rates below 95% with 9 days left',
         None, rebate, 'Prioritise modern trade orders at Guwahati, Mysuru, Varanasi, Patna, Raipur in week 26', 'Regional sales managers',
         f'1.5% x Rs {sum(mt_below.values()):,.1f} lakh modern trade value (Jul-Aug) = Rs {rebate:.1f} lakh')
add_risk('R07', 'Unverified figures: Patna oil plan line breaks the lane maximum; three dispatches lack GRN; Patna email (E01) contradicts the data.',
         'Data and AI use', 'Patna, Coimbatore, Surat, Guwahati', 5, 'Errors are present in the source files today',
         err.qty_cases / fc.loc['Patna'] * 100, None,
         'A14 re-issue Patna plan line and obtain GRN status before figures are used for commitments', 'Head of Supply Chain (Rohan Deshpande)',
         f'{err.qty_cases:,} cases of Patna oil plan unverifiable')
R = pd.DataFrame(risks)
R['sales_sort'] = R.sales.fillna(0)
R = R.sort_values(['rating', 'I', 'L', 'sales_sort'], ascending=False).reset_index(drop=True)
R['rank'] = R.index + 1
R['id'] = [f'R{i:02d}' for i in R['rank']]
TOP = R.head(8).copy()
KEYMAP = dict(zip(R.key, R.id))

# ---------------------------------------------------------------- actions
D10 = E.X['D10_Stakeholders']
actions = [
    ('Raise extra Varanasi supply per the Stage 5 requirement: ship in week 28 (covers weeks 28-29 while Pithampur is shut), week 30 and week 31. Pithampur supplies all five families incl. Atta (CP-2 OTIF 62%). Week-28 cases above Varanasi bay headroom are staged at Lucknow and transferred in week 29 (same state, 10 h).',
     'Pithampur; Varanasi via Lucknow', 'Head of Plant Operations', 0.0, 'Within own authority: no festival budget (standard stock-transfer cost)', '2026-09-28', 'A07 Lucknow bay; plant confirmation by 28 Sep', 'R01', 'Proposed', None),
    ('Raise extra Patna supply per the Stage 5 requirement: ship in week 28 (covers weeks 28-29), week 30 and week 31 from Pithampur, Atta included.',
     'Pithampur; Patna', 'Head of Plant Operations', 0.0, 'Within own authority: no festival budget', '2026-09-28', 'A08 Patna bay; A14 corrected oil line', 'R02', 'Proposed', None),
    ('Re-phase every Confirmed Pithampur week-29 load (12-18 Oct shutdown) into weeks 27-28 for Jaipur, Lucknow, Patna, Varanasi, Indore and Surat, within bay headroom.',
     'Pithampur; 6 depots', 'Plant head, Pithampur', 0.0, 'Within own authority', '2026-09-30', 'Bay headroom (A07, A08)', 'R03', 'Proposed', None),
    ('Convert Tentative lines for weeks 30-33 to Confirmed, or name the gap, on all lanes; CP-3 lanes to Guwahati and Bhubaneswar first.',
     'All plants and contract packers', 'Head of Supply Chain', 0.0, 'Within own authority', '2026-10-02', 'Plant capacity (D5b)', 'R04', 'Proposed', None),
    ('Secure signed lease renewals for Varanasi and Mysuru before 30 Sep, or a dated exit plan; if Mysuru is not renewed, Bengaluru serves Mysuru parties (same state, 4 h).',
     'Varanasi, Mysuru', 'National Head of Distribution (you)', 0.0, 'Lease terms escalated to MD (outside festival budget)', '2026-09-28', 'Landlord negotiation', 'R05', 'Proposed - escalated to MD', None),
    ('Sign the Sahyog Manpower renewal to at least 15 Nov so loader commitments for weeks 31-33 at Patna, Varanasi and Raipur can be relied on.',
     'Patna, Varanasi, Raipur', 'Head of Supply Chain', 0.0, 'Within own authority', '2026-10-09', 'Agency terms', 'R06', 'Proposed', None),
    ('Temporary bay at Lucknow (REQ-03): clears congestion (99% peak, dispatch paused 18-19 Sep) and stages Varanasi stock.',
     'Lucknow', 'National Head of Distribution (you)', 14.0, 'National Head of Distribution (limit 25)', '2026-09-30', 'None', 'R01', 'Proposed - awaiting approval', 'REQ-03'),
    ('Large temporary bay at Patna (REQ-02): headroom for the week-28 pre-build before the Pithampur shutdown at the highest-forecast depot.',
     'Patna', 'Regional sales manager, North', 32.0, 'MD or CFO (32 > National Head limit 25)', '2026-10-02', 'MD/CFO approval', 'R02', 'Proposed - awaiting MD/CFO approval', 'REQ-02'),
    ('Temporary bay at Bhubaneswar (REQ-04) for the East build (peak 90% of bay before extra supply).',
     'Bhubaneswar', 'Regional sales manager, East', 12.0, 'National Head of Distribution (12 > RSM limit 8)', '2026-10-05', 'A04 CP-3 confirmations', 'R04', 'Proposed - awaiting approval', 'REQ-04'),
    ('Festival loader crew at Patna (REQ-06) for peak weeks 30-31.',
     'Patna', 'Regional sales manager, North', 8.5, 'National Head of Distribution (8.5 > RSM limit 8)', '2026-10-12', 'A06 Sahyog renewal for cover after 25 Oct', 'R06', 'Proposed - awaiting approval', 'REQ-06'),
    ('Express safety-stock shipment to Guwahati (REQ-11) to bridge the 72-hour lane in weeks 29-31.',
     'Guwahati', 'Regional sales manager, East', 10.0, 'National Head of Distribution (10 > RSM limit 8)', '2026-10-07', 'CP-3 stock', 'R04', 'Proposed - awaiting approval', 'REQ-11'),
    ('Reefer van hire at Nashik (REQ-08) to hold chilled overflow while chiller 2 is derated to 2,000 cases a week.',
     'Nashik', 'Regional sales manager, West', 6.5, 'RSM West (limit 8)', '2026-10-05', 'None', 'R08', 'Proposed - awaiting approval', 'REQ-08'),
    ('Overtime budget at Raipur (REQ-10) to cover the loader gap if the Sahyog contract lapses on 25 Oct.',
     'Raipur', 'Regional sales manager, East', 3.5, 'RSM East (limit 8)', '2026-10-16', 'A06 outcome', 'R06', 'Proposed - awaiting approval', 'REQ-10'),
    ('Re-issue the Patna OIL-SF-1L week-27 plan line (5,200 cases breaks the 1,910 lane maximum) and obtain GRN status for DSP-0096, DSP-0097 and DSP-0098.',
     'Patna, Coimbatore, Surat, Guwahati', 'Head of Supply Chain', 0.0, 'Within own authority', '2026-09-24', 'None', 'R07', 'Proposed', None),
    ('Festival loader crew at Varanasi (REQ-05), CONDITIONAL on a signed lease (policy s5: no contract beyond lease expiry) and on A06.',
     'Varanasi', 'Regional sales manager, North', 9.0, 'National Head of Distribution (9 > RSM limit 8); raised by acting DM Ritu Verma', '2026-09-30', 'A05 signed lease; A06 Sahyog renewal', 'R06', 'Proposed - blocked until lease signed', 'REQ-05'),
]
excluded = [
    ('REQ-09', 'Nashik', 'Chiller repair acceleration', 28.0, 'Excluded for budget: proposed Rs {base:.1f} lakh + 28 = Rs {tot:.1f} lakh, above Rs 120 lakh; also above the National Head limit. The derate costs about {rej:,.0f} chilled cases in week 29, which the reefer van (A12, Rs 6.5 lakh) covers.',
     'Chiller 2 stays derated to week 29; a third trip would hit chilled service at the only full cold-chain depot. Compressor replacement is already ordered.'),
    ('REQ-13', 'Ludhiana', 'Extra trucks', 5.5, 'Excluded for budget: the Rs {rem:.1f} lakh headroom is held for REQ-01 (Rs 24 lakh) should the Varanasi lease be signed; Ludhiana is Green with a 1.5% projected shortfall.',
     'CP-1 lane runs at 88% in week 30 with no truck buffer; about 1,470 cases short on the full plan.'),
    ('REQ-01', 'Varanasi', 'Temporary bay', 24.0, 'Held, not proposed: lease expires 30 Sep and no bay contract may run beyond it (policy s5, E11). Rs 24 lakh of the headroom is reserved for it if the lease is signed (total would be Rs {tot:.1f} lakh).',
     'Varanasi stays at 108% projected peak; Lucknow staging (A01, A07) is the workaround.'),
    ('REQ-07', 'Mysuru', 'Extra loaders (weekend crew)', 4.0, 'Held: lease ends 30 Sep and no contract may run beyond it (policy s5). Resubmit once the lease is renewed.',
     'Mysuru weekend loader gap continues (agency fill 71%, C4 = 0).'),
    ('REQ-14', 'Jaipur', 'Temporary bay', 8.5, 'Not needed: Jaipur peak is 78% of bay (C3 = 100).', 'None expected.'),
    ('REQ-12', 'Kochi', 'Post-festival stock transfer', 2.5, 'Outside the festival window: Onam has passed and Kochi has no projected shortfall.', 'High rice and oil cover at Kochi persists into November.'),
]
ACT = []
DIR = {r.role: r for r in D10.itertuples()}


def who(role):
    for k, r in DIR.items():
        if k.startswith(role):
            name = r.name_fictional
            lim = r.approval_limit_rs_lakh
            if 'On leave' in str(r.status):
                name = 'Ritu Verma (acting; Ajay Tripathi on leave to 28 Sep)'
            return name, lim
    raise KeyError(role)
for i, a in enumerate(actions, 1):
    nm, lim = who(a[2])
    ACT.append(dict(id=f'A{i:02d}', desc=a[0], where=a[1], owner_role=a[2], owner=nm, authority=lim, cost=a[3], approval=a[4], deadline=a[5],
                    deps=a[6], risk=a[7], status=a[8], req=a[9]))
total = sum(a['cost'] for a in ACT)
for a in ACT:
    a['risk_id'] = KEYMAP[a['risk']]
EXC = [dict(req=e[0], depot=e[1], type=e[2], cost=e[3], reason=e[4].format(base=total, tot=total + e[3], rej=nk_rej, rem=120 - total), consequence=e[5]) for e in excluded]

out = dict(sens=sens, bounds=bounds, sum_conf=sum_conf.to_dict('records'), sum_all=sum_all.to_dict('records'), sum_plan=sum_plan.to_dict('records'),
           excess=excess.to_dict('records'), risks_all=R.to_dict('records'), risks=TOP.to_dict('records'), actions=ACT, excluded=EXC,
           budget=dict(total=total, budget=120.0, remaining=120.0 - total, conditional=33.0), rebate=rebate, mt_below=mt_below)
json.dump(out, open('/tmp/work/model.json', 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o), indent=1)
if __name__ == '__main__':
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 30)
    pd.set_option('display.max_colwidth', 60)
    print(pd.DataFrame(sens))
    print(pd.DataFrame(bounds))
    print(sum_all.round(1))
    print(R[['id', 'category', 'where', 'L', 'pct', 'sales', 'I', 'rating', 'band']].round(1))
    print(pd.DataFrame(ACT)[['id', 'owner', 'authority', 'cost', 'risk_id']])
    print(out['budget'])

# ---------------------------------------------------------------- supply requirement (critical depots) and feasibility
SHIPMAP = {28: 28, 29: 28, 30: 30, 31: 31, 32: 32, 33: 33, 26: 26, 27: 27}
req_rows = []
feas = []
caps = E.X['D6c_SKU_Line_Caps'].assign(family=lambda d: d.sku_code.map(E.FAM))
for dp in ['Varanasi', 'Patna']:
    w = WK[(WK.basis == 'all_cap') & (WK.depot == dp)]
    extra = {}
    for r in w[w.shortage > 0.5].itertuples():
        sw = SHIPMAP[r.week]
        extra[(r.family, sw)] = extra.get((r.family, sw), 0) + round(r.shortage)
    for (f, sw), q in sorted(extra.items(), key=lambda x: (x[0][1], x[0][0])):
        famcap = caps[(caps.depot == dp) & (caps.family == f)].max_cases_per_sku_line_per_week.sum()
        planned = E.d4[(E.d4.depot == dp) & (E.d4.family == f) & (E.d4.ship_week == sw) & ~E.d4.maint].qty_cases.sum()
        req_rows.append(dict(depot=dp, family=f, ship_week=sw, cases=q, plant='Pithampur', family_line_cap=famcap, planned=planned,
                             headroom=famcap - planned, within_cap=q <= famcap - planned, sales_lakh=q * REAL[f] / 1e5))
    fl = pd.DataFrame(E.flows(dp, 'all_cap', extra))
    lv = fl.groupby('week').agg(opening=('opening', 'sum'), receipts=('receipts', 'sum'), forecast=('forecast', 'sum'),
                                shortage=('shortage', 'sum'), closing=('closing', 'sum'))
    lv['peak'] = lv.opening + lv.receipts
    lv['bay'] = E.BAY[dp]
    lv['over_bay'] = (lv.peak - lv.bay).clip(lower=0)
    for wk, r in lv.iterrows():
        feas.append(dict(depot=dp, week=int(wk), **{k: float(v) for k, v in r.items()}))
REQ = pd.DataFrame(req_rows)
FEAS = pd.DataFrame(feas)
# Lucknow headroom in week 28 (all_cap)
lk = WK[(WK.basis == 'all_cap') & (WK.depot == 'Lucknow')].groupby('week').agg(o=('opening', 'sum'), r=('receipts', 'sum'))
lk_head = {int(w): float(E.BAY['Lucknow'] - (x.o + x.r)) for w, x in lk.iterrows()}
# Nashik chilled re-phase headroom
nk_all = E.d4[(E.d4.depot == 'Nashik') & (E.d4.family == 'Chilled')].groupby('ship_week').qty_cases.sum()
nk_head = {int(w): float(E.CHILL_CAP[('Nashik', w)] - q) for w, q in nk_all.items()}
m = json.load(open('/tmp/work/model.json'))
m.update(req=REQ.to_dict('records'), feas=FEAS.to_dict('records'), lk_head=lk_head, nk_head=nk_head)
m['budget']['conditional'] = 9.0
json.dump(m, open('/tmp/work/model.json', 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o), indent=1)
if __name__ == '__main__':
    print(REQ)
    print(FEAS)
    print(lk_head, nk_head)

# ---------------------------------------------------------------- extra register entries (checks not tied to engine corrections)
extra_reg = [
    ('Q2 FY27 Service Tracker 2026-08-30', 'Fill rate QTD, all depots', 'Weeks 14-22 only (to 30 Aug)', 'Used as is',
     'Weeks 23-26 (31 Aug-27 Sep) not in any file; tracker rule says keep totals until updated', 'C6 for all 19 depots is provisional; modern trade rebate exposure provisional', 'Missing'),
    ('Data Pack / D7b_Pending_Requests', 'REQ-01 to REQ-14', 'Cost only; no bay capacity in cases, no loader numbers', 'None',
     'Temporary bay size and crew size are not stated anywhere', 'Cannot prove REQ-02/03/04 bays absorb the projected overflow (e.g. Patna 1,381 cases week 28)', 'Missing'),
    ('Company Summary / D2 / E02', 'Varanasi stock held at Lucknow', 'Quantity not given in any file', 'None',
     'D3 lists stock by depot only; no lot is tagged as Varanasi-owned', 'Varanasi usable stock may be understated and Lucknow overstated; C1/C3 for both provisional', 'Missing'),
    ('D10_Stakeholders', 'Depot managers', '8 of 19 depot managers listed; no HR head', 'None',
     'Directory incomplete', 'Actions at unlisted depots are owned by the regional sales manager', 'Missing'),
    ('Data Pack / D1_Demand_History', 'Apr 2025-Aug 2026, 1,649 rows', 'Q1 FY27 cases and revenue by depot', 'No change: reconciles',
     'Matches Board Pack Table 1 (cases 000, revenue) and Annexure A (FY26 quarterly revenue) for all 19 depots; Apr-Aug 2026 realisation per case matches the Scoring Sheet values', 'Verified basis for forecast', 'Verified'),
    ('Q2 FY27 Service Tracker', 'Network fill rate QTD', 'Formula =D24/C24*100', '94.96%',
     'Recomputed from cases; agrees with Company Summary 95.0% (rounded)', 'None', 'Verified'),
    ('Data Pack / D9_Advance_Orders', 'Varanasi ADV-001..004, Patna ADV-005..020', 'Advance orders about 1.9-2.3 x last year', 'Kept',
     'Corroboration test: supported by same weeks last year (Q3 FY26 revenue +82% Varanasi, +82% Patna), festival calendar (D2) and related SKUs moving together. Not added to forecast (forecast rule is fixed)', 'Confirms Varanasi/Patna exposure; contradicts E01', 'Flagged'),
    ('D14_Notes_Emails', 'E01, E04, E06, E09, E10', 'Narrative claims (Patna stock fine; Sahyog will renew; CP-2 capacity fine; Kochi high cover; Coimbatore early build)', 'Logged as context',
     'Narrative rule: emails never override figures. E01 and E04 conflict with the data; E09/E10 agree with it', 'None on scores', 'Flagged'),
    ('Data Pack / D3_Stock_Position', 'offtake_per_day_last_7d', 'Available for all lots', 'Not used',
     'Offtake rule: 28-day rate used throughout; 7-day rate only an alternative where no closure/pause day falls in the 7 days', 'None', 'Flagged'),
]
reg_all = E.reg + [dict(source=a, ref=b, original=c, corrected=d, reason=e, impact=f, type=g) for a, b, c, d, e, f, g in extra_reg]
for i, x in enumerate(reg_all, 1):
    x['id'] = f'DV-{i:02d}'
m = json.load(open('/tmp/work/model.json'))
m['register'] = reg_all
json.dump(m, open('/tmp/work/model.json', 'w'), default=lambda o: o.item() if hasattr(o, 'item') else str(o), indent=1)
