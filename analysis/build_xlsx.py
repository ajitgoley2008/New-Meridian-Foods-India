import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.utils import get_column_letter as L
from openpyxl.comments import Comment

r = json.load(open('/tmp/work/results.json'))
m = json.load(open('/tmp/work/model.json'))
v = json.load(open('/tmp/work/verify_out.json'))
OUT = '/mnt/project-files/festival-readiness/Festival_Action_and_Risk_Registers.xlsx'
F = 'Arial'
HFILL = PatternFill('solid', fgColor='0E3D7E')
HFONT = Font(name=F, bold=True, color='FFFFFF', size=10)
BODY = Font(name=F, size=10)
BLUE = Font(name=F, size=10, color='0000FF')
GREEN_LINK = Font(name=F, size=10, color='008000')
BOLD = Font(name=F, size=10, bold=True)
TITLE = Font(name=F, size=14, bold=True, color='0E3D7E')
thin = Side(style='thin', color='D0D4DA')
BOX = Border(top=thin, bottom=thin, left=thin, right=thin)
G = PatternFill('solid', fgColor='C6EFCE')
A = PatternFill('solid', fgColor='FFEB9C')
R = PatternFill('solid', fgColor='FFC7CE')
GREY = PatternFill('solid', fgColor='F2F2F2')
MISS = PatternFill('solid', fgColor='FFF2CC')
wb = Workbook()


def sheet(name, title, note, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = name
    ws['A1'] = title
    ws['A1'].font = TITLE
    ws['A2'] = note
    ws['A2'].font = Font(name=F, size=9, italic=True, color='5B5F66')
    ws.sheet_view.showGridLines = False
    return ws


def header(ws, row, cols, widths=None):
    for i, c in enumerate(cols, 1):
        x = ws.cell(row, i, c)
        x.font = HFONT
        x.fill = HFILL
        x.alignment = Alignment(wrap_text=True, vertical='center')
        x.border = BOX
    ws.row_dimensions[row].height = 32
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[L(i)].width = w
    ws.freeze_panes = ws.cell(row + 1, 1)


def put(ws, row, col, val, fmt=None, font=None, wrap=False):
    x = ws.cell(row, col, val)
    x.font = font or BODY
    x.border = BOX
    if fmt:
        x.number_format = fmt
    if wrap:
        x.alignment = Alignment(wrap_text=True, vertical='top')
    else:
        x.alignment = Alignment(vertical='top')
    return x


def rag_cf(ws, rng):
    ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"Green"'], fill=G))
    ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"Amber"'], fill=A))
    ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"Red"'], fill=R))

# ======================================================== Supporting Calculations (built first; referenced)
sc = None
# ======================================================== 1 Depot Readiness Scores
ws = sheet('Depot Readiness Scores', 'Depot Readiness Scorecard - all 19 depots (as at 21 Sep 2026, weeks 26-33)',
           'Blue = input taken from validated data (see Supporting Calculations / Data Validation Log). Black = formula. Bands and weights from the Scoring and Risk Matrix Sheet s2.', first=True)
ws['A4'] = 'Weights'
ws['A4'].font = BOLD
wts = [('C1', 0.30), ('C2', 0.20), ('C3', 0.15), ('C4', 0.20), ('C5', 0.10), ('C6', 0.05)]
for i, (c, w) in enumerate(wts):
    ws.cell(4, 2 + i * 2, c).font = BOLD
    put(ws, 4, 3 + i * 2, w, '0%', BLUE)
ws['N4'] = 'Sum of weights'
ws['N4'].font = BOLD
put(ws, 4, 15, '=C4+E4+G4+I4+K4+M4', '0%')
ws['P4'] = '=IF(ROUND(O4,6)=1,"OK: weights total 100%","CHECK")'
ws['P4'].font = BOLD
H = 6
cols = ['Depot', 'Zone', 'C1 Stock cover score (forecast-weighted family avg)', 'C2 reliable inbound % (wk 26-29)', 'C2 Inbound confidence score',
        'C3 projected peak % of usable bay', 'C3 Bay headroom score', 'C4 labour ratio (avg committed/required x agency fill)', 'C4 Labour score',
        'C5 Compliance & transport score', 'C5 basis', 'Q2 QTD fill rate %', 'C6 Service history score', 'Weighted total', 'Zero components',
        'Band before override', 'RAG (after override)', 'Override applied', 'Forecast cases wk 26-33 (zone weight)', 'Rank (1 = least ready)', 'Provisional / flags']
header(ws, H, cols, [13, 8, 13, 11, 10, 11, 10, 13, 9, 10, 40, 10, 9, 10, 9, 10, 11, 30, 14, 9, 42])
flags = {
    'Patna': 'C1/C2/C3 provisional: OIL-SF-1L wk27 line (5,200) excluded as entry error; RAG Red in all sensitivities',
    'Varanasi': 'C1/C3 provisional: Varanasi stock held at Lucknow not quantified in data',
    'Lucknow': 'C1/C3 provisional: includes Varanasi-owned stock (quantity unknown)',
    'Coimbatore': 'DSP-0096 (1,800 ATTA-10) overdue without GRN - not counted',
    'Surat': 'DSP-0097 (1,500 RICE-10) breaks lane max - excluded',
    'Guwahati': 'DSP-0098 (1,200 OIL-SF-1L) breaks lane max - excluded',
    'Mysuru': 'D8a committed loaders corrected from running total',
    'Bhubaneswar': 'C4 ratio 0.9998 sits just under the 1.00 band edge',
}
S = sorted(r['scores'], key=lambda s: (s['zone'], s['depot']))
first = H + 1
last = H + len(S)
for i, s in enumerate(S):
    row = H + 1 + i
    put(ws, row, 1, s['depot'], font=BOLD)
    put(ws, row, 2, s['zone'])
    put(ws, row, 3, f"=SUMPRODUCT(('Supporting Calculations'!$A$6:$A$102=A{row})*'Supporting Calculations'!$K$6:$K$102*'Supporting Calculations'!$H$6:$H$102)/SUMIF('Supporting Calculations'!$A$6:$A$102,A{row},'Supporting Calculations'!$H$6:$H$102)", '0.00', GREEN_LINK)
    put(ws, row, 4, s['C2_pct'] / 100, '0.0%', BLUE)
    put(ws, row, 5, f'=IF(D{row}>=0.9,100,IF(D{row}>=0.75,70,IF(D{row}>=0.6,40,0)))', '0')
    put(ws, row, 6, s['C3_pct'] / 100, '0.0%', BLUE)
    put(ws, row, 7, f'=IF(F{row}<=0.85,100,IF(F{row}<=0.95,70,IF(F{row}<=1,40,0)))', '0')
    put(ws, row, 8, s['C4_ratio'], '0.0000', BLUE)
    put(ws, row, 9, f'=IF(H{row}>=1,100,IF(H{row}>=0.9,70,IF(H{row}>=0.8,40,0)))', '0')
    put(ws, row, 10, s['C5'], '0', BLUE)
    put(ws, row, 11, s['C5_notes'], wrap=True)
    put(ws, row, 12, s['fill_rate'] / 100, '0.00%', BLUE)
    put(ws, row, 13, f'=IF(L{row}>=0.95,100,IF(L{row}>=0.93,60,20))', '0')
    put(ws, row, 14, f'=C{row}*$C$4+E{row}*$E$4+G{row}*$G$4+I{row}*$I$4+J{row}*$K$4+M{row}*$M$4', '0.00', BOLD)
    put(ws, row, 15, f'=COUNTIF(C{row},0)+COUNTIF(E{row},0)+COUNTIF(G{row},0)+COUNTIF(I{row},0)+COUNTIF(J{row},0)+COUNTIF(M{row},0)', '0')
    put(ws, row, 16, f'=IF(N{row}>=80,"Green",IF(N{row}>=60,"Amber","Red"))')
    put(ws, row, 17, f'=IF(O{row}>=2,"Red",IF(AND(O{row}=1,P{row}="Green"),"Amber",P{row}))', font=BOLD)
    put(ws, row, 18, f'=IF(O{row}>=2,"Two or more zero components: Red",IF(O{row}=1,IF(P{row}="Green","One zero component: capped at Amber","One zero component: cap applies, band already "&P{row}),"None"))', wrap=True)
    put(ws, row, 19, s['forecast_26_33'], '#,##0', BLUE)
    put(ws, row, 20, f'=RANK(N{row},$N${first}:$N${last},1)', '0')
    put(ws, row, 21, flags.get(s['depot'], ''), wrap=True)
    if s['depot'] in flags:
        ws.cell(row, 21).fill = MISS
rag_cf(ws, f'P{first}:Q{last}')
ws.conditional_formatting.add(f'C{first}:M{last}', CellIsRule(operator='equal', formula=['0'], font=Font(name=F, bold=True, color='C00000')))
ws.auto_filter.ref = f'A{H}:U{last}'
z0 = last + 2
ws.cell(z0, 1, 'Zone and network readiness (weighted by forecast cases, weeks 26-33)').font = BOLD
header_row = z0 + 1
for i, c in enumerate(['Zone', 'Depots', 'Forecast cases', 'Weighted score', 'Simple mean (for reference only)', 'RAG band', 'Green', 'Amber', 'Red'], 1):
    x = ws.cell(header_row, i, c)
    x.font = HFONT
    x.fill = HFILL
    x.border = BOX
    x.alignment = Alignment(wrap_text=True)
for j, z in enumerate(['East', 'North', 'South', 'West', 'Network']):
    row = header_row + 1 + j
    put(ws, row, 1, z, font=BOLD)
    crit = f'$B${first}:$B${last},A{row}'
    if z == 'Network':
        put(ws, row, 2, f'=COUNTA($A${first}:$A${last})')
        put(ws, row, 3, f'=SUM($S${first}:$S${last})', '#,##0')
        put(ws, row, 4, f'=SUMPRODUCT($N${first}:$N${last},$S${first}:$S${last})/C{row}', '0.0', BOLD)
        put(ws, row, 5, f'=AVERAGE($N${first}:$N${last})', '0.0')
        for k, c in enumerate(['Green', 'Amber', 'Red']):
            put(ws, row, 7 + k, f'=COUNTIF($Q${first}:$Q${last},"{c}")')
    else:
        put(ws, row, 2, f'=COUNTIF({crit})')
        put(ws, row, 3, f'=SUMIF({crit},$S${first}:$S${last})', '#,##0')
        put(ws, row, 4, f'=SUMPRODUCT(($B${first}:$B${last}=A{row})*$N${first}:$N${last}*$S${first}:$S${last})/C{row}', '0.0', BOLD)
        put(ws, row, 5, f'=AVERAGEIF({crit},$N${first}:$N${last})', '0.0')
        for k, c in enumerate(['Green', 'Amber', 'Red']):
            put(ws, row, 7 + k, f'=COUNTIFS($B${first}:$B${last},A{row},$Q${first}:$Q${last},"{c}")')
    put(ws, row, 6, f'=IF(D{row}>=80,"Green",IF(D{row}>=60,"Amber","Red"))')
rag_cf(ws, f'F{header_row+1}:F{header_row+5}')
NET_ROW = header_row + 5

# ======================================================== 2 Weekly Stock Cover
ws2 = sheet('Weekly Stock Cover', 'Weekly Stock Cover and Shortage Analysis - depot x SKU family x week (weeks 26-33)',
            'Basis "Confirmed" = Confirmed lines only (verified supply). "Confirmed+Tentative" = full latest plan (provisional). Both exclude Pithampur week-29 lines (plant shut, D5b) and cap chilled receipts at bay capacity. Opening wk26 = usable stock at 21 Sep; later openings link to prior closing.')
cols = ['Depot', 'Zone', 'SKU family', 'Supply basis', 'Week', 'Opening usable stock', 'Receipts (eligible)', 'Forecast demand (incl. gift-pack uplift)', 'Of which gift-pack uplift',
        'Available', 'Closing stock', 'Shortage (unmet demand)', 'Cover after week (days, vs next week forecast)', 'Status', 'Pithampur wk-29 cases removed', 'Chilled cases rejected (over bay cap)']
header(ws2, 4, cols, [12, 7, 20, 18, 6, 11, 11, 12, 10, 11, 11, 11, 12, 11, 11, 11])
WK = [w for w in r['weekly'] if w['basis'] in ('confirmed_cap', 'all_cap')]
WK.sort(key=lambda w: (w['basis'] != 'confirmed_cap', w['zone'], w['depot'], w['family'], w['week']))
row = 5
for w in WK:
    put(ws2, row, 1, w['depot'])
    put(ws2, row, 2, w['zone'])
    put(ws2, row, 3, w['family'])
    put(ws2, row, 4, 'Confirmed' if w['basis'] == 'confirmed_cap' else 'Confirmed+Tentative')
    put(ws2, row, 5, w['week'])
    if w['week'] == 26:
        put(ws2, row, 6, round(w['opening'], 1), '#,##0', BLUE)
    else:
        put(ws2, row, 6, f'=K{row-1}', '#,##0')
    put(ws2, row, 7, w['receipts'], '#,##0', BLUE)
    put(ws2, row, 8, round(w['forecast'], 1), '#,##0', BLUE)
    put(ws2, row, 9, round(w['forecast_gft'], 1), '#,##0', BLUE)
    put(ws2, row, 10, f'=F{row}+G{row}', '#,##0')
    put(ws2, row, 11, f'=MAX(0,J{row}-H{row})', '#,##0')
    put(ws2, row, 12, f'=MAX(0,H{row}-J{row})', '#,##0;-#,##0;-')
    nxt = f'H{row+1}' if w['week'] < 33 else f'H{row}'
    put(ws2, row, 13, f'=K{row}/({nxt}/7)', '0.0')
    put(ws2, row, 14, f'=IF(L{row}>0.5,"SHORT",IF(M{row}<7,"Low (<7 days)",IF(M{row}>28,"Excess (>28 days)","OK")))')
    put(ws2, row, 15, w['excluded_maint'], '#,##0;-#,##0;-', BLUE)
    put(ws2, row, 16, w['chilled_rejected'], '#,##0;-#,##0;-', BLUE)
    row += 1
WK_LAST = row - 1
ws2.auto_filter.ref = f'A4:P{WK_LAST}'
ws2.conditional_formatting.add(f'N5:N{WK_LAST}', CellIsRule(operator='equal', formula=['"SHORT"'], fill=R))
ws2.conditional_formatting.add(f'N5:N{WK_LAST}', CellIsRule(operator='equal', formula=['"Low (<7 days)"'], fill=A))
# shortage summary on separate area to the right
c0 = 18
ws2.cell(4, c0, 'Depot shortage summary (formulas over the table)').font = BOLD
for i, c in enumerate(['Depot', 'Forecast wk26-33', 'Short - Confirmed', '% of forecast', 'Short - Confirmed+Tentative', '% of forecast', 'Impact level (cases %)'], 0):
    x = ws2.cell(5, c0 + i, c)
    x.font = HFONT
    x.fill = HFILL
    x.alignment = Alignment(wrap_text=True)
    ws2.column_dimensions[L(c0 + i)].width = 13
for j, d in enumerate(sorted({w['depot'] for w in WK})):
    rr = 6 + j
    put(ws2, rr, c0, d)
    put(ws2, rr, c0 + 1, f'=SUMIFS($H$5:$H${WK_LAST},$A$5:$A${WK_LAST},{L(c0)}{rr},$D$5:$D${WK_LAST},"Confirmed")', '#,##0')
    put(ws2, rr, c0 + 2, f'=SUMIFS($L$5:$L${WK_LAST},$A$5:$A${WK_LAST},{L(c0)}{rr},$D$5:$D${WK_LAST},"Confirmed")', '#,##0')
    put(ws2, rr, c0 + 3, f'={L(c0+2)}{rr}/{L(c0+1)}{rr}', '0.0%')
    put(ws2, rr, c0 + 4, f'=SUMIFS($L$5:$L${WK_LAST},$A$5:$A${WK_LAST},{L(c0)}{rr},$D$5:$D${WK_LAST},"Confirmed+Tentative")', '#,##0')
    put(ws2, rr, c0 + 5, f'={L(c0+4)}{rr}/{L(c0+1)}{rr}', '0.0%')
    p = f'{L(c0+5)}{rr}'
    put(ws2, rr, c0 + 6, f'=IF({p}<0.01,"1 Minor",IF({p}<0.03,"2 Moderate",IF({p}<=0.06,"3 Serious",IF({p}<=0.1,"4 Major","5 Severe"))))')
ws2.conditional_formatting.add(f'{L(c0+6)}6:{L(c0+6)}24', FormulaRule(formula=[f'LEFT({L(c0+6)}6,1)="5"'], fill=R))
ws2.conditional_formatting.add(f'{L(c0+6)}6:{L(c0+6)}24', FormulaRule(formula=[f'LEFT({L(c0+6)}6,1)="4"'], fill=A))
# requirement table
rq0 = 28
ws2.cell(rq0, c0, 'Additional cases required - critical depots (plant request; ship week 28 covers weeks 28-29 because Pithampur is shut in week 29)').font = BOLD
for i, c in enumerate(['Depot', 'SKU family', 'Ship week', 'Cases', 'Plant', 'Family line-cap headroom', 'Within lane caps?'], 0):
    x = ws2.cell(rq0 + 1, c0 + i, c)
    x.font = HFONT
    x.fill = HFILL
for j, q in enumerate(m['req']):
    rr = rq0 + 2 + j
    for i, val in enumerate([q['depot'], q['family'], q['ship_week'], q['cases'], q['plant'], q['headroom']]):
        put(ws2, rr, c0 + i, val, '#,##0' if i in (3, 5) else None, BLUE if i in (3, 5) else None)
    put(ws2, rr, c0 + 6, f'=IF({L(c0+3)}{rr}<={L(c0+5)}{rr},"Yes","NO")')
RQ_LAST = rq0 + 1 + len(m['req'])
put(ws2, RQ_LAST + 1, c0, 'Total', font=BOLD)
put(ws2, RQ_LAST + 1, c0 + 3, f'=SUM({L(c0+3)}{rq0+2}:{L(c0+3)}{RQ_LAST})', '#,##0', BOLD)

# ======================================================== 3 Action Register
ws3 = sheet('Action Register', 'Action Register - prioritised festival readiness actions (all PROPOSED; none approved or committed)',
            'Owner and limit from D10 Stakeholders (active directory; acting arrangements applied). Approval routing per Policy s1: DM 2, RSM 8, National Head 25, MD/CFO above 25.')
cols = ['Action ID', 'Description', 'Depot / plant', 'Owner', 'Owner role', "Owner's spending authority (Rs lakh)", 'Cost (Rs lakh)', 'Within owner authority?',
        'Required approval / escalation', 'Completion deadline', 'Dependencies', 'Linked risk', 'D7b request', 'Current status']
header(ws3, 4, cols, [8, 60, 18, 18, 22, 11, 9, 11, 32, 11, 26, 8, 12, 22])
for j, a in enumerate(m['actions']):
    rr = 5 + j
    vals = [a['id'], a['desc'], a['where'], a['owner'], a['owner_role'], a['authority'], a['cost'], None, a['approval'], a['deadline'], a['deps'], a['risk_id'], a['req'] or '-', a['status']]
    for i, val in enumerate(vals, 1):
        if i == 8:
            put(ws3, rr, i, f'=IF(G{rr}<=F{rr},"Yes","No - escalate")')
        else:
            put(ws3, rr, i, val, '0.0' if i in (6, 7) else None, BLUE if i == 7 else None, wrap=i in (2, 9, 11, 14))
AL = 4 + len(m['actions'])
put(ws3, AL + 1, 2, 'Total proposed expenditure (Rs lakh)', font=BOLD)
put(ws3, AL + 1, 7, f'=SUM(G5:G{AL})', '0.0', BOLD)
put(ws3, AL + 2, 2, 'Budget cap (Rs lakh)', font=BOLD)
put(ws3, AL + 2, 7, 120, '0.0', BLUE)
put(ws3, AL + 3, 2, 'Check', font=BOLD)
put(ws3, AL + 3, 7, f'=IF(G{AL+1}<=G{AL+2},"Within budget","OVER BUDGET")', None, BOLD)
put(ws3, AL + 4, 2, 'Number of actions (10-15 required)', font=BOLD)
put(ws3, AL + 4, 7, f'=COUNTA(A5:A{AL})', '0', BOLD)
ws3.conditional_formatting.add(f'H5:H{AL}', CellIsRule(operator='equal', formula=['"Yes"'], fill=G))
ws3.conditional_formatting.add(f'H5:H{AL}', CellIsRule(operator='notEqual', formula=['"Yes"'], fill=A))
ws3.auto_filter.ref = f'A4:N{AL}'

# ======================================================== 4 Risk Register
ws4 = sheet('Risk Register', 'Top Eight Festival Risk Register (fixed matrix: Scoring and Risk Matrix Sheet s5)',
            'Impact level = higher of the cases-short % and sales-at-risk scales. Sales at risk = cases short x realisation per case (Atta 1,216; Chilled 1,768; Oil 1,945; Ready mix 1,338; Rice 1,399; Snacking 1,459). Ranked by rating, then impact, likelihood, sales at risk.')
cols = ['Rank', 'Risk ID', 'Description', 'Category', 'Affected depot / plant', 'Likelihood level', 'Likelihood', 'Likelihood rationale', 'Cases short % of forecast', 'Sales at risk (Rs lakh)',
        'Impact level', 'Impact', 'Rating (L x I)', 'Band', 'Response required', 'Mitigation (actions)', 'Accountable owner', 'Quantification basis']
header(ws4, 4, cols, [6, 7, 48, 16, 22, 9, 13, 30, 10, 10, 8, 10, 8, 10, 26, 40, 24, 34])
for j, k in enumerate(m['risks_all']):
    rr = 5 + j
    pct = None if k['pct'] in (None, 'nan') or (isinstance(k['pct'], float) and k['pct'] != k['pct']) else k['pct'] / 100
    sal = None if k['sales'] in (None, 'nan') or (isinstance(k['sales'], float) and k['sales'] != k['sales']) else k['sales']
    put(ws4, rr, 1, k['rank'])
    put(ws4, rr, 2, k['id'], font=BOLD)
    put(ws4, rr, 3, k['desc'], wrap=True)
    put(ws4, rr, 4, k['category'])
    put(ws4, rr, 5, k['where'], wrap=True)
    put(ws4, rr, 6, k['L'], '0', BLUE)
    put(ws4, rr, 7, f'=INDEX({{"Rare","Unlikely","Possible","Likely","Almost certain"}},F{rr})')
    put(ws4, rr, 8, k['lik_reason'], wrap=True)
    put(ws4, rr, 9, pct if pct is not None else 'n/a', '0.0%', BLUE)
    put(ws4, rr, 10, sal if sal is not None else 'n/a', '#,##0.0', BLUE)
    pi = f'IF(ISNUMBER(I{rr}),IF(I{rr}<0.01,1,IF(I{rr}<0.03,2,IF(I{rr}<=0.06,3,IF(I{rr}<=0.1,4,5)))),0)'
    si = f'IF(ISNUMBER(J{rr}),IF(J{rr}<5,1,IF(J{rr}<25,2,IF(J{rr}<=75,3,IF(J{rr}<=150,4,5)))),0)'
    put(ws4, rr, 11, f'=MAX({pi},{si})', '0')
    put(ws4, rr, 12, f'=INDEX({{"Minor","Moderate","Serious","Major","Severe"}},K{rr})')
    put(ws4, rr, 13, f'=F{rr}*K{rr}', '0', BOLD)
    put(ws4, rr, 14, f'=IF(M{rr}<=5,"Low",IF(M{rr}<=11,"Medium",IF(M{rr}<=19,"High","Critical")))', font=BOLD)
    put(ws4, rr, 15, f'=IF(M{rr}<=5,"Monitor",IF(M{rr}<=11,"RSM reviews weekly",IF(M{rr}<=19,"Named owner and mitigation within 2 days","MD informed within 24 hours")))', wrap=True)
    put(ws4, rr, 16, k['mitigation'], wrap=True)
    put(ws4, rr, 17, k['owner'], wrap=True)
    put(ws4, rr, 18, k['basis'], wrap=True)
    if k['rank'] > 8:
        for c in range(1, 19):
            ws4.cell(rr, c).fill = GREY
RL = 4 + len(m['risks_all'])
put(ws4, RL + 1, 3, 'Rows 13-14 (grey) are assessed but fall outside the top eight.', font=Font(name=F, size=9, italic=True))
for txt, fill in (('"Critical"', R), ('"High"', PatternFill('solid', fgColor='F8CBAD')), ('"Medium"', A), ('"Low"', G)):
    ws4.conditional_formatting.add(f'N5:N{RL}', CellIsRule(operator='equal', formula=[txt], fill=fill))
ws4.auto_filter.ref = f'A4:R{RL}'

# ======================================================== 5 Budget Summary
ws5 = sheet('Budget Summary', 'Budget Summary - festival readiness budget Rs 120 lakh', 'All values link to the Action Register. Proposed spend is not approved until the named approver signs.')
rows = [('Festival readiness budget (Rs lakh)', 120, '0.0', BLUE),
        ('Total proposed expenditure', f"='Action Register'!G{AL+1}", '0.0', GREEN_LINK),
        ('Remaining budget', '=B5-B6', '0.0', None),
        ('Utilisation', '=B6/B5', '0.0%', None),
        ('Of which unconditional', f"=B6-B10", '0.0', None),
        ('Of which conditional (blocked until Varanasi lease signed: REQ-05)', f"=SUMIF('Action Register'!N5:N{AL},\"*blocked*\",'Action Register'!G5:G{AL})", '0.0', GREEN_LINK),
        ('Budget check', '=IF(B6<=B5,"PASS: within Rs 120 lakh","FAIL: over budget")', None, BOLD),
        ('Spend needing MD/CFO approval (single item > Rs 25 lakh)', f"=SUMIF('Action Register'!G5:G{AL},\">25\")", '0.0', GREEN_LINK),
        ('Spend within National Head authority (Rs 8-25 lakh items)', f"=SUMIFS('Action Register'!G5:G{AL},'Action Register'!G5:G{AL},\">8\",'Action Register'!G5:G{AL},\"<=25\")", '0.0', GREEN_LINK),
        ('Spend within RSM authority (<= Rs 8 lakh items)', f"=SUMIFS('Action Register'!G5:G{AL},'Action Register'!G5:G{AL},\">0\",'Action Register'!G5:G{AL},\"<=8\")", '0.0', GREEN_LINK),
        ('Total D7b requests (all 14)', 168, '0.0', BLUE),
        ('Requests excluded or held', '=SUM(D20:D25)', '0.0', None)]
ws5.column_dimensions['A'].width = 62
ws5.column_dimensions['B'].width = 26
for j, (lab, val, fmt, font) in enumerate(rows):
    put(ws5, 5 + j, 1, lab, font=BOLD)
    put(ws5, 5 + j, 2, val, fmt, font)
ws5.conditional_formatting.add('B11', FormulaRule(formula=['LEFT(B11,4)="PASS"'], fill=G))
ws5.conditional_formatting.add('B11', FormulaRule(formula=['LEFT(B11,4)="FAIL"'], fill=R))
ws5.cell(18, 1, 'Requests excluded or held, and consequences').font = BOLD
hdr = ['Request', 'Depot', 'Type', 'Cost (Rs lakh)', 'Reason', 'Consequence of exclusion', 'Budget if added (Rs lakh)', 'Fits in budget?']
for i, c in enumerate(hdr, 1):
    x = ws5.cell(19, i, c)
    x.font = HFONT
    x.fill = HFILL
    x.alignment = Alignment(wrap_text=True)
for c, w in zip('CDEFGH', [22, 10, 60, 50, 12, 12]):
    ws5.column_dimensions[c].width = w
for j, e in enumerate(m['excluded']):
    rr = 20 + j
    for i, val in enumerate([e['req'], e['depot'], e['type'], e['cost'], e['reason'], e['consequence']], 1):
        put(ws5, rr, i, val, '0.0' if i == 4 else None, BLUE if i == 4 else None, wrap=i in (5, 6))
    put(ws5, rr, 7, f'=$B$6+D{rr}', '0.0')
    put(ws5, rr, 8, f'=IF(G{rr}<=$B$5,"Yes","No")')
ws5.cell(27, 1, 'Approval routing (Policy s1, D10)').font = BOLD
for j, (a, b) in enumerate([('Depot manager', 2), ('Regional sales manager', 8), ('National Head of Distribution', 25), ('Managing Director or CFO', 'Above 25')]):
    put(ws5, 28 + j, 1, a)
    put(ws5, 28 + j, 2, b, None, BLUE)

# ======================================================== 6 Data Validation Log
ws6 = sheet('Data Validation Log', 'Data Validation Register', 'Hard-limit, corroboration, snapshot, latest-version, received-stock, narrative, mapping and offtake rules applied (Scoring Sheet s3-4, Policy s3). Missing values are named, never set to zero.')
cols = ['ID', 'Type', 'Source file / worksheet', 'Record or reference', 'Original value', 'Corrected value', 'Reason', 'Impact on readiness calculations']
header(ws6, 4, cols, [7, 13, 26, 34, 30, 22, 60, 46])
for j, x in enumerate(m['register']):
    rr = 5 + j
    for i, val in enumerate([x['id'], x['type'], x['source'], x['ref'], x['original'], x['corrected'], x['reason'], x['impact']], 1):
        put(ws6, rr, i, val, wrap=True)
    if x['type'] in ('Missing', 'Provisional'):
        for c in range(1, 9):
            ws6.cell(rr, c).fill = MISS
DL = 4 + len(m['register'])
ws6.conditional_formatting.add(f'B5:B{DL}', FormulaRule(formula=['LEFT(B5,9)="Corrected"'], fill=PatternFill('solid', fgColor='DDEBF7')))
ws6.auto_filter.ref = f'A4:H{DL}'
put(ws6, DL + 2, 1, 'Counts', font=BOLD)
for j, t in enumerate(['Missing', 'Provisional', 'Corrected*', 'Duplicated', 'Flagged', 'Verified']):
    put(ws6, DL + 3 + j, 2, t.replace('*', ''))
    put(ws6, DL + 3 + j, 3, f'=COUNTIF($B$5:$B${DL},"{t}")', '0')

# ======================================================== 7 Supporting Calculations
ws7 = sheet('Supporting Calculations', 'Supporting Calculations - C1 by family, sensitivities, verification, methodology',
            'C1 ratio = (usable stock 21 Sep + in-transit not yet due + Confirmed inbound shipped wk 26-29) / family forecast wk 26-29. Score bands 1.10+=100, 1.00-1.09=80, 0.90-0.99=60, 0.80-0.89=40, <0.80=0.')
cols = ['Depot', 'Zone', 'SKU family', 'Growth factor (Apr-Aug 26 / 25)', 'Usable stock 21 Sep', 'In transit not yet due', 'Confirmed inbound wk 26-29 (chilled capped)',
        'Forecast wk 26-29 (incl. gift packs)', 'Of which gift-pack uplift', 'Cover ratio', 'Family C1 score', 'Physical stock 21 Sep (before usability tests)']
header(ws7, 5, cols, [12, 8, 20, 11, 11, 10, 12, 12, 10, 9, 9, 13])
ZN = {s['depot']: s['zone'] for s in r['scores']}
for j, f in enumerate(r['families']):
    rr = 6 + j
    put(ws7, rr, 1, f['depot'])
    put(ws7, rr, 2, ZN[f['depot']])
    put(ws7, rr, 3, f['family'])
    put(ws7, rr, 4, f['growth'], '0.0000', BLUE)
    put(ws7, rr, 5, round(f['usable'], 1), '#,##0', BLUE)
    put(ws7, rr, 6, f['in_transit'], '#,##0', BLUE)
    put(ws7, rr, 7, f['confirmed_in_26_29'], '#,##0', BLUE)
    put(ws7, rr, 8, round(f['forecast_26_29'], 2), '#,##0', BLUE)
    put(ws7, rr, 9, round(f['forecast_gft_26_29'], 2), '#,##0', BLUE)
    put(ws7, rr, 10, f'=(E{rr}+F{rr}+G{rr})/H{rr}', '0.000')
    put(ws7, rr, 11, f'=IF(J{rr}>=1.1,100,IF(J{rr}>=1,80,IF(J{rr}>=0.9,60,IF(J{rr}>=0.8,40,0))))', '0')
    put(ws7, rr, 12, round(f['physical'], 1), '#,##0', BLUE)
assert 6 + len(r['families']) - 1 == 102
ws7.auto_filter.ref = 'A5:L102'
c = 14
ws7.cell(5, c, 'Sensitivity tests (does the RAG change?)').font = BOLD
for i, h in enumerate(['Scenario', 'Depot', 'Base total', 'Scenario total', 'Base RAG', 'Scenario RAG', 'RAG changed?']):
    x = ws7.cell(6, c + i, h)
    x.font = HFONT
    x.fill = HFILL
    ws7.column_dimensions[L(c + i)].width = 14 if i else 44
for j, sv in enumerate(m['sens']):
    rr = 7 + j
    for i, val in enumerate([sv['scenario'], sv['depot'], sv['base_total'], sv['total'], sv['base_rag'], sv['rag']]):
        put(ws7, rr, c + i, val, '0.00' if i in (2, 3) else None)
    put(ws7, rr, c + 6, f'=IF({L(c+4)}{rr}={L(c+5)}{rr},"No","YES")')
rr = 7 + len(m['sens']) + 2
ws7.cell(rr, c, 'Independent verification (separate script, openpyxl only)').font = BOLD
for i, h in enumerate(['Depot', 'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'Independent total', 'Scorecard total', 'Match?']):
    x = ws7.cell(rr + 1, c + i, h)
    x.font = HFONT
    x.fill = HFILL
for j, (dname, e) in enumerate(v.items()):
    q = rr + 2 + j
    put(ws7, q, c, dname)
    for i, k in enumerate(['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'total']):
        put(ws7, q, c + 1 + i, e[k], '0.00', BLUE)
    srow = first + [s['depot'] for s in S].index(dname)
    put(ws7, q, c + 8, f"='Depot Readiness Scores'!N{srow}", '0.00', GREEN_LINK)
    put(ws7, q, c + 9, f'=IF(ABS({L(c+7)}{q}-{L(c+8)}{q})<0.01,"MATCH","DIFF")')
rr = rr + 2 + len(v) + 2
ws7.cell(rr, c, 'Rule boundary cases (scored exactly per rule; flagged for reader)').font = BOLD
for j, b in enumerate(m['bounds']):
    put(ws7, rr + 1 + j, c, f"{b['depot']} - {b['item']}")
    put(ws7, rr + 1 + j, c + 1, b['value'], '0.0000')
    put(ws7, rr + 1 + j, c + 2, b['threshold'])
rr = rr + 2 + len(m['bounds']) + 1
ws7.cell(rr, c, 'Method notes and assumptions').font = BOLD
notes = [
    'Forecast: day k (k=0 = 21 Sep 2026) uses D1 month of 22 Sep 2025 + k, spread evenly over the days of the month, x growth factor (Apr-Aug 2026 / Apr-Aug 2025, depot x family). Gift packs add ratio x parent family forecast at the 10 launch depots.',
    'Stock: snapshots rolled to 21 Sep (28-day offtake x days elapsed from the largest lot; life reduced; GRNs after snapshot added). Usable = Available, >14 days life, and only the part sellable before life minus 7 days.',
    'GRN lots have no shelf-life field: assumed manufactured on dispatch date (no usable quantity changes under this assumption).',
    'Inbound: old SKU codes mapped via SKU master; latest issue date per depot/source/SKU/week; lines above D6c lane maximum excluded as entry errors.',
    'C1 counts Confirmed lines in weeks 26-29 including Pithampur week 29 (C1 definition); C2 treats them as unreliable. Stage 5 removes them (zero plant capacity). Sensitivity shown above.',
    'C3: start from usable stock 21 Sep; each week add all planned (latest-version) inbound, take the peak, then remove forecast; stock floored at zero.',
    'C4: weekly committed / required averaged over weeks 26-33, x agency 8-week fill rate. Sahyog commitments after 25 Oct set to 0 (contract unsigned, Policy s6). Mysuru running total corrected.',
    'C5: deductions applied first, then the lease cap of 40 (ambiguous order; cap-first gives Varanasi 20, RAG unchanged).',
    'C6: Q2 tracker cases despatched / ordered (weeks 14-22). Weeks 23-26 not available: provisional.',
    'Missing data is never set to zero; none of the six components is missing for any depot.',
]
for j, t in enumerate(notes):
    put(ws7, rr + 1 + j, c, t, wrap=True)
    ws7.merge_cells(start_row=rr + 1 + j, start_column=c, end_row=rr + 1 + j, end_column=c + 8)
    ws7.row_dimensions[rr + 1 + j].height = 30

for w in wb.worksheets:
    w.sheet_properties.pageSetUpPr.fitToPage = True
    w.page_setup.orientation = 'landscape'
wb.save(OUT)
print('saved', OUT, 'network row', NET_ROW)
