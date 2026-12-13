import json, re
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

r = json.load(open('/tmp/work/results.json'))
m = json.load(open('/tmp/work/model.json'))
v = json.load(open('/tmp/work/verify_out.json'))
S = {s['depot']: s for s in r['scores']}
Z = r['zone']
N = r['network']
B = m['budget']
TOP = m['risks']
OUT = '/mnt/project-files/festival-readiness/Festival_Readiness_MD_Submission.docx'

f1 = lambda x: f'{x:,.1f}'
f0 = lambda x: f'{x:,.0f}'
REQ = {(q['depot'], q['family'], q['ship_week']): q['cases'] for q in m['req']}


def q(d, f, w):
    return f0(REQ[(d, f, w)])
fam_short = {'Atta': 'Atta', 'Edible oil': 'Oil', 'Ready mix and culinary': 'Ready mix', 'Rice': 'Rice', 'Snacking': 'Snacking'}


def wk28(d):
    return ', '.join(f'{fam_short[f]} {q(d, f, 28)}' for f in ['Atta', 'Edible oil', 'Ready mix and culinary', 'Rice', 'Snacking'])
tot28 = {d: sum(c for (dd, f, w), c in REQ.items() if dd == d and w == 28) for d in ('Varanasi', 'Patna')}
worst = sorted(r['scores'], key=lambda s: s['total'])[:5]

brief = [
    ('h', 'Decision requested'),
    ('p', f"Approve the festival readiness plan at Rs {f1(B['total'])} lakh of the Rs 120 lakh budget, including the Patna large temporary bay (Rs 32 lakh, above my Rs 25 lakh limit). "
          "Direct a signed lease or dated exit for Varanasi and Mysuru by 28 September. Nothing is committed until each approver signs."),
    ('h', 'Readiness'),
    ('p', f"Network score {f1(N['score'])} (Amber), weighted by forecast cases: {N['green']} Green, {N['amber']} Amber, {N['red']} Red depots. "
          f"North {f1(Z['North']['score'])} (Red), East {f1(Z['East']['score'])} (Amber), West {f1(Z['West']['score'])} and South {f1(Z['South']['score'])} (Green)."),
    ('p', 'Least ready: ' + '; '.join(f"{w['depot']} {f1(w['total'])} ({w['rag']})" for w in worst) + '.'),
    ('h', 'Top three risks (all Critical, 25)'),
    ('b', f"Pithampur shuts in week 29 (12-18 Oct): {f0(float(TOP[0]['basis'].split()[0].replace(',', '')))} cases short at six depots unless loads move to weeks 27-28."),
    ('b', f"Patna: {f0(m['sum_all'][[x['depot'] for x in m['sum_all']].index('Patna')]['shortage'])} cases ({f1(TOP[1]['pct'])}%) short even with every tentative load; Atta supplier on 62% on-time-in-full."),
    ('b', f"Varanasi: {f0(m['sum_all'][[x['depot'] for x in m['sum_all']].index('Varanasi')]['shortage'])} cases ({f1(TOP[2]['pct'])}%) short; bay already at 108% of capacity."),
    ('h', 'Spend'),
    ('p', f"Rs {f1(B['total'])} lakh proposed (Rs {f1(B['conditional'])} lakh conditional on the Varanasi lease), Rs {f1(B['remaining'])} lakh remaining, held for the Varanasi bay if the lease is signed. "
          "Chiller acceleration (Rs 28 lakh) is excluded; a reefer van covers it."),
    ('h', 'Unresolved information'),
    ('p', "Patna oil plan line (5,200 cases) breaks the lane limit: Patna scores are provisional but stay Red. Three dispatches lack goods receipts. "
          "Fill rates stop at 30 August. Varanasi stock held at Lucknow and temporary bay sizes are not recorded."),
]

plant_email = [
    ('p', 'To: Vikram Joshi (Pithampur), Sanjay Kulkarni (Ranjangaon). Cc: Meera Iyer'),
    ('p', 'Subject: Festival supply - confirm by 12:00, Monday 28 September'),
    ('p', 'Please confirm these additional cases for despatch:'),
    ('b', f"Pithampur to Varanasi, week 28 (ship 7 Oct): {wk28('Varanasi')} (total {f0(tot28['Varanasi'])}). Week 30: Oil {q('Varanasi','Edible oil',30)}, Ready mix {q('Varanasi','Ready mix and culinary',30)}, Rice {q('Varanasi','Rice',30)}. Week 31: Oil {q('Varanasi','Edible oil',31)}, Ready mix {q('Varanasi','Ready mix and culinary',31)}."),
    ('b', f"Pithampur to Patna, week 28: {wk28('Patna')} (total {f0(tot28['Patna'])}). Week 30: Oil {q('Patna','Edible oil',30)}, Ready mix {q('Patna','Ready mix and culinary',30)}, Rice {q('Patna','Rice',30)}. Week 31: Oil {q('Patna','Edible oil',31)}, Ready mix {q('Patna','Ready mix and culinary',31)}."),
    ('b', 'Pithampur: move every Confirmed week-29 load to weeks 27-28.'),
    ('b', 'Ranjangaon to Nashik: move 720 week-29 chilled cases, 400 to week 28 and 320 to week 30.'),
    ('p', 'Reply with any line you cannot meet.'),
]

depot_email = [
    ('p', 'To: Sadaf Ali (Lucknow), Manish Kumar (Patna), Sasmita Mohanty (Bhubaneswar), Ritu Verma (Varanasi, acting), Rakesh Singh (Sahyog Manpower). Cc: Kunal Sharma, Sourav Dutta, Rohan Deshpande'),
    ('p', 'Subject: Festival bays and loaders - confirmations due'),
    ('b', 'Temporary bays: Lucknow one bay in use by 30 September; Patna one large bay by 2 October, subject to MD/CFO approval; Bhubaneswar one bay by 5 October. Confirm usable capacity in cases by 28 September.'),
    ('b', 'Sahyog: send the signed renewal to 15 November by 9 October. Loaders needed weeks 30-33 (19 Oct-15 Nov): Patna 28, 28, 27, 26; Varanasi 23, 23, 22, 21; Raipur 23, 23, 22, 21.'),
    ('b', 'Patna festival crew for weeks 30-31: confirm names by 12 October.'),
    ('b', 'Varanasi crew is on hold until the lease is signed; no contract may run past 30 September.'),
    ('p', 'Please acknowledge by 17:00 on 25 September.'),
]

ver = '; '.join([f"Varanasi {v['Varanasi']['total']:.2f}", f"Patna {v['Patna']['total']:.2f}", f"Bengaluru {v['Bengaluru']['total']:.2f}"])
method = [
    ('p', "AI instructions. Claude was told to act as National Head of Distribution, apply only the fixed Scoring and Risk Matrix Sheet and Policy sheet, never invent missing values, treat emails as context and not as data, and keep verified and provisional figures apart. All data is fictional. The output is a draft; I own every figure."),
    ('p', "Calculation rules. Forecast = same days last year x growth (April-August 2026 over 2025) plus gift-pack uplift at launch depots. Readiness = C1 stock cover 30%, C2 inbound confidence 20%, C3 bay headroom 15%, C4 labour 20%, C5 compliance 10%, C6 service 5%; one zero caps at Amber, two make Red; zone and network weighted by week 26-33 forecast cases. Risks = likelihood x impact on the fixed scales."),
    ('p', f"Independently verified (separate script; Data Pack D1, D3, D4, D4b, D5a, D6a, D6c, D7a, D8a, D8b; Q2 Service Tracker): readiness totals {ver}, all matching the scorecard. D1 also reconciles to Board Pack Table 1 and Annexure A."),
    ('p', "Assumptions. Receipts land in their ship week; stock cannot go below zero; received lots were made on their dispatch date; the C5 lease cap is applied after deductions."),
    ('p', "Corrections. Snapshots rolled to 21 September; 398 old SKU codes mapped; 60 superseded plan lines removed; Patna oil line and two dispatches excluded for breaking lane limits; Mysuru loader running total converted to weekly; Sahyog commitments after 25 October not relied on; near-expiry and QC-hold stock removed."),
    ('p', "Data gaps. Fill rate after 30 August; Varanasi stock held at Lucknow; temporary bay sizes; goods receipt for DSP-0096; correct Patna oil quantity."),
]


def words(blocks):
    return sum(len(re.findall(r"[A-Za-z0-9][A-Za-z0-9,.'%/-]*", t)) for k, t in blocks)
counts = {'brief': words(brief), 'plant': words(plant_email), 'depot': words(depot_email), 'method': words(method)}

doc = Document()
st = doc.styles['Normal']
st.font.name = 'Arial'
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
for s in ('Heading 1', 'Heading 2', 'Heading 3', 'Title'):
    doc.styles[s].font.name = 'Arial'
    doc.styles[s].font.color.rgb = RGBColor(0x0E, 0x3D, 0x7E)
for sec in doc.sections:
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin = sec.bottom_margin = Cm(2)
t = doc.add_paragraph()
rn = t.add_run('Meridian Foods India - Festival Readiness Plan')
rn.bold = True
rn.font.size = Pt(18)
rn.font.color.rgb = RGBColor(0x0E, 0x3D, 0x7E)
p = doc.add_paragraph('Submission to the Managing Director, Aarav Menon | From: National Head of Distribution | Date: 25 September 2026 | Data as at 21 September 2026 | All data fictional')
p.runs[0].font.size = Pt(9)
p.runs[0].italic = True
p = doc.add_paragraph('Companion files: Festival_Readiness_Dashboard.html and Festival_Action_and_Risk_Registers.xlsx. Every figure below matches both.')
p.runs[0].font.size = Pt(9)


def render(title, blocks, limit, n):
    doc.add_heading(title, level=1)
    cap = doc.add_paragraph(f'{n} words (limit {limit})' if limit else f'{n} words')
    cap.runs[0].font.size = Pt(8)
    cap.runs[0].font.color.rgb = RGBColor(0x5B, 0x5F, 0x66)
    for k, txt in blocks:
        if k == 'h':
            pp = doc.add_paragraph()
            rr = pp.add_run(txt)
            rr.bold = True
            pp.paragraph_format.space_after = Pt(0)
        elif k == 'b':
            doc.add_paragraph(txt, style='List Bullet')
        else:
            doc.add_paragraph(txt)
render('Section 1: Managing Director brief', brief, 300, counts['brief'])
render('Section 2: Email to plant heads', plant_email, 150, counts['plant'])
render('Section 3: Email to depot managers and labour agency', depot_email, 150, counts['depot'])
render('Section 4: AI methodology note', method, None, counts['method'])
doc.save(OUT)
json.dump(dict(counts=counts, brief=brief, plant=plant_email, depot=depot_email, method=method), open('/tmp/work/doc_text.json', 'w'), indent=1)
print(counts)
