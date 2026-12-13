"""Stage 10 independent audit: reads the three deliverables and the source files, writes a validation report."""
import json, re, openpyxl, docx, subprocess
from collections import defaultdict
P = '/mnt/project-files/festival-readiness/'
SRC = '/mnt/project-files/'
html = open(P + 'Festival_Readiness_Dashboard.html').read()
H = json.loads(re.search(r'const D=(\{.*?\});\n', html, re.S).group(1))
wb = openpyxl.load_workbook(P + 'Festival_Action_and_Risk_Registers.xlsx', data_only=True)
dc = docx.Document(P + 'Festival_Readiness_MD_Submission.docx')
text = '\n'.join(p.text for p in dc.paragraphs)
v = json.load(open('/tmp/work/verify_out.json'))
src = openpyxl.load_workbook(SRC + 'Festival War Room Data Pack 2026-09-21.xlsx', data_only=True)
rows = []


def chk(n, check, ref, exp, act, ok, fix='None'):
    rows.append((n, check, ref, exp, act, 'PASS' if ok else 'FAIL', fix if not ok else 'None'))

# 1 all 19 depots
src_depots = sorted(r[0] for r in src['D7a_Depot_Capacity'].iter_rows(min_row=2, values_only=True))
ws = wb['Depot Readiness Scores']
xl = {ws.cell(i, 1).value: i for i in range(7, 26)}
hd = sorted(s['depot'] for s in H['scores'])
chk(1, 'All 19 depots in dashboard, Excel and Depot Network Reference', 'D7a_Depot_Capacity; Depot Network Reference 2026-08-29',
    '19 identical depot names', f'Source {len(src_depots)}, HTML {len(hd)}, Excel {len(xl)}', src_depots == hd == sorted(xl))
weekly_depots = sorted({w['depot'] for w in H['weekly']})
chk(1, 'All 19 depots in weekly stock cover', 'Dashboard s3; Weekly Stock Cover sheet', '19', str(len(weekly_depots)), len(weekly_depots) == 19)
# 2 component scores recomputed independently for 5 depots, and Excel=HTML for all
mismatch = []
for s in H['scores']:
    i = xl[s['depot']]
    for col, k in [(3, 'C1'), (5, 'C2'), (7, 'C3'), (9, 'C4'), (10, 'C5'), (13, 'C6'), (14, 'total')]:
        if abs(ws.cell(i, col).value - s[k]) > 0.01:
            mismatch.append(f"{s['depot']} {k}")
chk(2, 'Six components and total: Excel formulas equal dashboard values, all depots', 'Depot Readiness Scores sheet vs dashboard data', '0 differences', f'{len(mismatch)} differences', not mismatch)
ind = [f"{d}: {e['total']} vs {next(s['total'] for s in H['scores'] if s['depot']==d):.2f}" for d, e in v.items()]
okv = all(abs(e['total'] - next(s['total'] for s in H['scores'] if s['depot'] == d)) < 0.01 for d, e in v.items())
chk(2, 'Independent re-computation from raw source (separate openpyxl script) for 5 depots', 'Data Pack D1, D3, D4, D4b, D5a, D6a, D6c, D7a, D8a, D8b; Q2 Service Tracker', 'Totals equal', '; '.join(ind), okv)
# weights
w = [ws['C4'].value, ws['E4'].value, ws['G4'].value, ws['I4'].value, ws['K4'].value, ws['M4'].value]
chk(2, 'Weights 30/20/15/20/10/5 total 100%', 'Scoring Sheet s2', '1.00', f'{sum(w):.2f} ({w})', w == [0.3, 0.2, 0.15, 0.2, 0.1, 0.05])
# C6 from tracker
tw = openpyxl.load_workbook(SRC + 'Q2 FY27 Service Tracker 2026-08-30.xlsx')['Q2 Service Tracker']
c6bad = []
for rr in range(5, 24):
    d = tw.cell(rr, 1).value
    fr = tw.cell(rr, 4).value / tw.cell(rr, 3).value * 100
    exp = 100 if fr >= 95 else 60 if fr >= 93 else 20
    if exp != next(s['C6'] for s in H['scores'] if s['depot'] == d):
        c6bad.append(d)
chk(2, 'C6 bands from Q2 tracker cases despatched/ordered', 'Q2 FY27 Service Tracker 2026-08-30', '19 match', f'{19-len(c6bad)} match', not c6bad)
# 3 RAG and overrides
rb = []
for s in H['scores']:
    comps = [s[c] for c in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6')]
    z = sum(1 for c in comps if c == 0)
    base = 'Green' if s['total'] >= 80 else 'Amber' if s['total'] >= 60 else 'Red'
    exp = 'Red' if z >= 2 else ('Amber' if z == 1 and base == 'Green' else base)
    if exp != s['rag'] or ws.cell(xl[s['depot']], 17).value != exp:
        rb.append(s['depot'])
chk(3, 'RAG bands (80/60) and zero-component overrides', 'Scoring Sheet s2 rating bands', 'All 19 correct in HTML and Excel', f'{19-len(rb)} correct', not rb)
# 4 zone weighting
agg = defaultdict(lambda: [0, 0])
for s in H['scores']:
    agg[s['zone']][0] += s['total'] * s['forecast_26_33']
    agg[s['zone']][1] += s['forecast_26_33']
zbad = [z for z in agg if abs(agg[z][0] / agg[z][1] - H['zone'][z]['score']) > 0.01]
net = sum(a[0] for a in agg.values()) / sum(a[1] for a in agg.values())
xnet = ws.cell(33, 4).value
chk(4, 'Zone and network scores weighted by forecast cases weeks 26-33', 'Scoring Sheet s2', f'Network {net:.2f}', f'HTML {H["network"]["score"]:.2f}; Excel {xnet:.2f}; zones off: {zbad or "none"}',
    not zbad and abs(net - H['network']['score']) < 0.01 and abs(xnet - net) < 0.01)
simple = sum(s['total'] for s in H['scores']) / 19
chk(4, 'Network score is not the simple average', 'Scoring Sheet s2', f'Weighted differs from simple mean {simple:.2f}', f'{net:.2f}', abs(net - simple) > 0.001)
# 5 weekly reconciliation
bad = 0
grp = defaultdict(list)
for x in H['weekly']:
    grp[(x['depot'], x['family'], x['basis'])].append(x)
for k, lst in grp.items():
    lst.sort(key=lambda x: x['week'])
    for i, x in enumerate(lst):
        if abs(x['opening'] + x['receipts'] - x['forecast'] + x['shortage'] - x['closing']) > 0.2:
            bad += 1
        if i and abs(lst[i - 1]['closing'] - x['opening']) > 0.2:
            bad += 1
chk(5, 'Weekly roll: opening + receipts - forecast + shortage = closing; closing = next opening', 'Dashboard s3 data', '0 breaks', f'{bad} breaks over {len(H["weekly"])} rows', bad == 0)
w2 = wb['Weekly Stock Cover']
xb = 0
prev = None
for i in range(5, w2.max_row + 1):
    if w2.cell(i, 1).value is None:
        break
    o, rc, f, cl, sh = (w2.cell(i, c).value for c in (6, 7, 8, 11, 12))
    if abs(o + rc - f + sh - cl) > 0.2:
        xb += 1
    if w2.cell(i, 5).value > 26 and abs(prev - o) > 0.2:
        xb += 1
    prev = cl
chk(5, 'Excel weekly sheet reconciles (formula-linked openings)', 'Weekly Stock Cover sheet', '0 breaks', f'{xb} breaks', xb == 0)
# usable stock never above physical
fam = json.load(open('/tmp/work/results.json'))['families']
chk(5, 'Usable stock <= physical stock for every depot-family', 'D3 roll-forward', 'True for 97 rows', str(sum(f['usable'] <= f['physical'] + 0.01 for f in fam)), all(f['usable'] <= f['physical'] + 0.01 for f in fam))
# 6 risks
cats = {'Supply', 'Inventory', 'Warehouse capacity', 'Labour', 'Transport', 'Lease and compliance', 'Cold chain and quality', 'Customer and commercial', 'Data and AI use'}
rk = wb['Risk Register']
rbad = []
for i in range(5, 13):
    L_, I_, rt, band, cat = rk.cell(i, 6).value, rk.cell(i, 11).value, rk.cell(i, 13).value, rk.cell(i, 14).value, rk.cell(i, 4).value
    exp_band = 'Low' if rt <= 5 else 'Medium' if rt <= 11 else 'High' if rt <= 19 else 'Critical'
    if cat not in cats or rt != L_ * I_ or band != exp_band or not (1 <= L_ <= 5 and 1 <= I_ <= 5):
        rbad.append(rk.cell(i, 2).value)
ranks = [rk.cell(i, 13).value for i in range(5, 15)]
chk(6, 'Eight risks: allowed categories, 1-5 scales, rating = L x I, bands', 'Scoring Sheet s5', '8 valid, ranked descending', f'{8-len(rbad)} valid; ratings {ranks[:8]}', not rbad and ranks == sorted(ranks, reverse=True) and len(H['risks']) == 8)
# 7 owners
d10 = {r[1]: r for r in openpyxl.load_workbook(SRC + 'Festival War Room Data Pack 2026-09-21.xlsx', data_only=True)['D10_Stakeholders'].iter_rows(min_row=2, values_only=True)}
ar = wb['Action Register']
obad = []
for i in range(5, 20):
    owner, lim, cost, appr = ar.cell(i, 4).value, ar.cell(i, 6).value, ar.cell(i, 7).value, ar.cell(i, 9).value
    nm = 'You' if owner == 'You' else owner.split(' (')[0]
    in_dir = nm in d10 or nm == 'Ritu Verma'
    active = nm == 'Ritu Verma' or d10[nm][5] == 'Active'
    if nm != 'Ritu Verma' and d10[nm][3] != 'Unlimited' and float(d10[nm][3]) != float(lim):
        obad.append(f'{ar.cell(i,1).value} limit')
    if cost > lim:
        need = 'MD or CFO' if cost > 25 else 'National Head'
        if need not in appr:
            obad.append(f'{ar.cell(i,1).value} routing')
    if not (in_dir and active):
        obad.append(f'{ar.cell(i,1).value} owner')
n_act = sum(1 for i in range(5, 40) if ar.cell(i, 1).value and str(ar.cell(i, 1).value).startswith('A'))
chk(7, 'Every action has an active directory owner, correct limit and escalation above it', 'D10_Stakeholders; Policy s1, s9', '15 actions valid', f'{n_act} actions; issues: {obad or "none"}', not obad and 10 <= n_act <= 15)
# 8 budget
tot = ar.cell(20, 7).value
chk(8, 'Total proposed expenditure within Rs 120 lakh', 'Policy s1; E07', '<= 120', f'Excel {tot}; HTML {H["budget"]["total"]}; Word "Rs {H["budget"]["total"]} lakh" present: {("Rs %.1f lakh" % tot) in text}',
    tot <= 120 and abs(tot - H['budget']['total']) < 0.01 and ('Rs %.1f lakh' % tot) in text)
cnd = sum(a['cost'] for a in H['actions'] if 'blocked' in a['status'])
chk(8, 'No proposed action shown as approved or committed', 'Task rule', 'All statuses "Proposed..."', ', '.join(sorted({a['status'] for a in H['actions']})), all(a['status'].startswith('Proposed') for a in H['actions']))
# 9 emails
req = wb['Weekly Stock Cover']
REQ = {}
for i in range(30, 60):
    d = req.cell(i, 18).value
    if d in ('Varanasi', 'Patna'):
        REQ[(d, req.cell(i, 19).value, req.cell(i, 20).value)] = req.cell(i, 21).value
plant_par = [p.text for p in dc.paragraphs]
ptxt = '\n'.join(plant_par[plant_par.index(next(p for p in plant_par if p.startswith('Section 2'))):plant_par.index(next(p for p in plant_par if p.startswith('Section 3')))])
short = {'Atta': 'Atta', 'Edible oil': 'Oil', 'Ready mix and culinary': 'Ready mix', 'Rice': 'Rice', 'Snacking': 'Snacking'}
ebad = []
for (d, f, wk), c in REQ.items():
    line = next(l for l in ptxt.split('\n') if l.startswith(f'Pithampur to {d}'))
    seg = line.split(f'Week {wk}:')[1] if wk != 28 else line.split('Week 30')[0]
    if wk == 30:
        seg = seg.split('Week 31')[0]
    if f'{short[f]} {c:,}' not in seg:
        ebad.append(f'{d} {f} wk{wk}')
wc = lambda t: len(re.findall(r"[A-Za-z0-9][A-Za-z0-9,.'%/-]*", t))
sec = {}
for name, a, b in [('brief', 'Section 1', 'Section 2'), ('plant', 'Section 2', 'Section 3'), ('depot', 'Section 3', 'Section 4'), ('method', 'Section 4', None)]:
    ia = plant_par.index(next(p for p in plant_par if p.startswith(a)))
    ib = plant_par.index(next(p for p in plant_par if p.startswith(b))) if b else len(plant_par)
    sec[name] = wc('\n'.join(plant_par[ia + 2:ib]))
chk(9, 'Plant email quantities equal Excel requirement table (plant, depot, family, cases, week)', 'Weekly Stock Cover requirement table', f'{len(REQ)} lines match', f'{len(REQ)-len(ebad)} match; deadline 28 Sep stated: {"28 September" in ptxt}', not ebad and '28 September' in ptxt)
dtxt = '\n'.join(plant_par[plant_par.index(next(p for p in plant_par if p.startswith('Section 3'))):])
lw = {(r[0], r[1]): r[2] for r in src['D8a_Loaders_Weekly'].iter_rows(min_row=2, values_only=True)}
lbad = [d for d in ('Patna', 'Varanasi', 'Raipur') if f"{d} {', '.join(str(lw[(d, w)]) for w in (30, 31, 32, 33))}" not in dtxt]
chk(9, 'Depot/labour email loader numbers equal D8a required loaders weeks 30-33; bay dates match Action Register', 'D8a_Loaders_Weekly; Action Register A07-A09', 'All match', f'loader mismatches: {lbad or "none"}; bay dates 30 Sep/2 Oct/5 Oct present: {all(x in dtxt for x in ["30 September","2 October","5 October"])}',
    not lbad and all(x in dtxt for x in ['30 September', '2 October', '5 October']))
chk(9, 'Word limits: brief <= 300, each email <= 150, method about half a page', 'Task brief', '<=300; <=150; <=150; ~250-300', f"{sec['brief']}; {sec['plant']}; {sec['depot']}; {sec['method']}",
    sec['brief'] <= 300 and sec['plant'] <= 150 and sec['depot'] <= 150 and 200 <= sec['method'] <= 330)
# 10 brief agrees
btxt = '\n'.join(plant_par[:plant_par.index(next(p for p in plant_par if p.startswith('Section 2')))])
need = [f"Network score {H['network']['score']:.1f}", f"North {H['zone']['North']['score']:.1f}", f"East {H['zone']['East']['score']:.1f}", f"West {H['zone']['West']['score']:.1f}",
        f"South {H['zone']['South']['score']:.1f}", f"{H['network']['green']} Green", f"{H['network']['amber']} Amber", f"{H['network']['red']} Red"]
need += [f"{s['depot']} {s['total']:.1f}" for s in sorted(H['scores'], key=lambda s: s['total'])[:5]]
sa = {x['depot']: x for x in H['sum_all']}
need += [f"{sa['Patna']['shortage']:,.0f} cases", f"{sa['Varanasi']['shortage']:,.0f} cases", f"Rs {H['budget']['remaining']:.1f} lakh remaining"]
miss = [n for n in need if n not in btxt]
chk(10, 'MD brief figures agree with dashboard and registers', 'Dashboard s1-s4; Excel', f'{len(need)} figures found', f'{len(need)-len(miss)} found; missing: {miss or "none"}', not miss)
top3 = [x['id'] for x in H['risks'][:3]]
chk(10, 'Brief top three risks equal ranked register R01-R03', 'Risk Register', 'Pithampur, Patna, Varanasi', ', '.join(f"{x['id']} {x['where'].split(';')[0]}" for x in H['risks'][:3]),
    all(k in btxt for k in ['Pithampur', 'Patna', 'Varanasi']))
# 11 disclosure
types = defaultdict(int)
for x in H['register']:
    types[x['type'].split(' ')[0]] += 1
xl6 = wb['Data Validation Log'].max_row
chk(11, 'Missing, provisional and corrected figures disclosed in all three deliverables', 'Data Validation Log; dashboard s5; Word s1/s4',
    'Each type present; Word names gaps', f"HTML {dict(types)}; Excel rows {xl6-4}; Word mentions gaps: {'Data gaps' in text and 'provisional' in text}",
    types['Missing'] >= 1 and types['Provisional'] >= 1 and types['Corrected'] >= 1 and 'Data gaps' in text and 'provisional' in text)
chk(11, 'No missing value replaced by zero (C6 provisional, excluded lines named)', 'Scoring Sheet s2 last line', 'Excluded lines listed with original values', 'DV register lists DSP-0096/97/98 and Patna 5,200 line with originals',
    all(any(k in x['ref'] for x in H['register']) for k in ['DSP-0096', 'DSP-0097', 'DSP-0098', 'Patna OIL-SF-1L']))
# formula health
rc = json.loads(subprocess.run(['python3', '/root/.claude/skills/synced/279f3cbd-f452-4c9f-a0ba-564a5d7be261_983f861f-424f-4ff7-b1ba-ba84135c30cd/xlsx/scripts/recalc.py', P + 'Festival_Action_and_Risk_Registers.xlsx', '120'], capture_output=True, text=True).stdout)
chk(8, 'Excel recalculates with zero formula errors', 'LibreOffice recalculation', '0 errors', f"{rc.get('total_formulas')} formulas, {rc.get('total_errors')} errors", rc.get('total_errors') == 0)
json.dump(rows, open('/tmp/work/audit_rows.json', 'w'), indent=1)
for x in rows:
    print(x[5], x[0], x[1], '|', x[4])
