"""Independent re-computation (openpyxl only, no pandas, no engine code) for three depots."""
import openpyxl, datetime as dt, calendar, sys, json
wb = openpyxl.load_workbook('/mnt/project-files/Festival War Room Data Pack 2026-09-21.xlsx', data_only=True)


def rows(name):
    ws = wb[name]
    it = ws.iter_rows(values_only=True)
    h = next(it)
    return [list(r) for r in it], list(h)
sku, _ = rows('SKU_Master')
fam = {r[0]: r[2] for r in sku}
life = {r[0]: r[5] for r in sku}
old = {r[6]: r[0] for r in sku if r[6]}
gft = {r[7]: r[8] for r in sku if r[7]}
launch = [x.strip() for x in sku[-1][10].split(',')]
d1, _ = rows('D1_Demand_History')
tw = openpyxl.load_workbook('/mnt/project-files/Q2 FY27 Service Tracker 2026-08-30.xlsx')['Q2 Service Tracker']
out = {}
for DEP in sys.argv[1:]:
    # forecast
    fc = {}
    fams = sorted(set(r[3] for r in d1 if r[1] == DEP))
    for f in fams:
        a26 = sum(r[4] for r in d1 if r[1] == DEP and r[3] == f and r[0] in ('2026-04', '2026-05', '2026-06', '2026-07', '2026-08'))
        a25 = sum(r[4] for r in d1 if r[1] == DEP and r[3] == f and r[0] in ('2025-04', '2025-05', '2025-06', '2025-07', '2025-08'))
        g = a26 / a25
        month = {r[0]: r[4] * 1000 for r in d1 if r[1] == DEP and r[3] == f}
        for k in range(56):
            d = dt.date(2025, 9, 22) + dt.timedelta(k)
            v = month[d.strftime('%Y-%m')] / calendar.monthrange(d.year, d.month)[1] * g
            if DEP in launch and f in gft:
                v *= 1 + gft[f]
            fc[(f, 26 + k // 7)] = fc.get((f, 26 + k // 7), 0) + v
    # stock
    d3, _ = rows('D3_Stock_Position')
    lots = [r for r in d3 if r[1] == DEP]
    snap = dt.date.fromisoformat(lots[0][0])
    el = (dt.date(2026, 9, 21) - snap).days
    big = {}
    for r in lots:
        if r[2] not in big or r[5] > big[r[2]][5]:
            big[r[2]] = r
    L = []
    for r in lots:
        q = r[5] - (r[7] * el if r is big[r[2]] else 0)
        L.append((r[2], q, r[6] - el, r[7], r[9]))
    off = {r[2]: r[7] for r in lots}
    log, _ = rows('D4b_Dispatch_Receipt_Log')
    for r in log:
        if r[4] == DEP and r[7] and snap < dt.date.fromisoformat(r[7]) <= dt.date(2026, 9, 21):
            L.append((r[5], r[8], life[r[5]] - (dt.date(2026, 9, 21) - dt.date.fromisoformat(r[1])).days, off[r[5]], 'Available'))
    us = {}
    for s, q, lf, o, st in L:
        u = 0 if st != 'Available' or lf <= 14 else (min(q, o * (lf - 7)) if q / o > lf - 7 else q)
        us[fam[s]] = us.get(fam[s], 0) + u
    # inbound
    d4, _ = rows('D4_Inbound_Plan')
    caps = {(r[0], r[1]): r[2] for r in rows('D6c_SKU_Line_Caps')[0]}
    best = {}
    for r in d4:
        if r[5] != DEP:
            continue
        s = old.get(r[6], r[6])
        key = (r[4], s, r[2])
        if key not in best or r[1] > best[key][1]:
            best[key] = r
    lines = [r for r in best.values() if r[7] <= caps[(DEP, old.get(r[6], r[6]))]]
    otif = {r[0]: r[4] for r in rows('D5a_Plants')[0]}
    num = den = 0
    for f in fams:
        c = sum(r[7] for r in lines if fam[old.get(r[6], r[6])] == f and r[2] <= 29 and r[8] == 'Confirmed')
        if f == 'Chilled':
            c = sum(min(sum(r[7] for r in lines if fam[old.get(r[6], r[6])] == f and r[2] == w and r[8] == 'Confirmed'), 2000 if DEP == 'Nashik' else 600) for w in range(26, 30))
        f4 = sum(fc[(f, w)] for w in range(26, 30))
        x = (us.get(f, 0) + c) / f4
        sc = 100 if x >= 1.1 else 80 if x >= 1 else 60 if x >= .9 else 40 if x >= .8 else 0
        num += sc * f4
        den += f4
    C1 = num / den
    p4 = [r for r in lines if r[2] <= 29]
    rel = sum(r[7] for r in p4 if r[8] == 'Confirmed' and otif[r[4]] >= 80 and not (r[4] == 'Pithampur' and r[2] == 29))
    pct = rel / sum(r[7] for r in p4) * 100
    C2 = 100 if pct >= 90 else 70 if pct >= 75 else 40 if pct >= 60 else 0
    bay = {r[0]: r[5] for r in rows('D7a_Depot_Capacity')[0]}[DEP]
    lvl = sum(us.values())
    pk = 0
    for w in range(26, 34):
        i = 0
        for f in fams:
            q = sum(r[7] for r in lines if fam[old.get(r[6], r[6])] == f and r[2] == w)
            if f == 'Chilled':
                q = min(q, (2000 if w <= 29 else 2600) if DEP == 'Nashik' else 600)
            i += q
        pk = max(pk, lvl + i)
        lvl = max(0, lvl + i - sum(fc[(f, w)] for f in fams))
    cp = pk / bay * 100
    C3 = 100 if cp <= 85 else 70 if cp <= 95 else 40 if cp <= 100 else 0
    lw = sorted([r for r in rows('D8a_Loaders_Weekly')[0] if r[0] == DEP], key=lambda r: r[1])
    ag = [r for r in rows('D8b_Agency_and_Headcount')[0] if r[0] == DEP][0]
    com = [r[3] for r in lw]
    if DEP == 'Mysuru':
        com = [com[0]] + [com[i] - com[i - 1] for i in range(1, 8)]
    if ag[4] != 'Signed' and ag[3] < '2026-11-15':
        com = [c if (dt.date(2026, 9, 21) + dt.timedelta(7 * i)).isoformat() <= ag[3] else 0 for i, c in enumerate(com)]
    x = sum(c / r[2] for c, r in zip(com, lw)) / 8 * ag[2] / 100
    C4 = 100 if x >= 1 else 70 if x >= .9 else 40 if x >= .8 else 0
    lanes = [r for r in rows('D6a_Lanes')[0] if r[1] == DEP]
    lease = {r[0]: r[6] for r in rows('D7a_Depot_Capacity')[0]}[DEP]
    C5 = 100 - (20 if max(r[2] for r in lanes) > 48 else 0) - (20 if ag[4] != 'Signed' and ag[3] < '2026-11-15' else 0)
    if lease < '2026-11-30':
        C5 = min(C5, 40)
    for r in range(5, 24):
        if tw.cell(r, 1).value == DEP:
            fr = tw.cell(r, 4).value / tw.cell(r, 3).value * 100
    C6 = 100 if fr >= 95 else 60 if fr >= 93 else 20
    tot = .3 * C1 + .2 * C2 + .15 * C3 + .2 * C4 + .1 * C5 + .05 * C6
    out[DEP] = dict(C1=round(C1, 2), C2=C2, C2pct=round(pct, 2), C3=C3, C3pct=round(cp, 2), C4=C4, C4x=round(x, 4), C5=C5, C6=C6, fill=round(fr, 2), total=round(tot, 2))
print(json.dumps(out, indent=1))
