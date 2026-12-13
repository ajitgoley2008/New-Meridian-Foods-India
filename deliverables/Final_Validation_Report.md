# Final Validation Report - Festival Readiness Plan

Independent audit of the three deliverables against the Meridian source files. Prepared 25 Sep 2026 (scenario date). Each check was re-run by a separate audit script that reads the delivered files themselves (HTML data block, recalculated Excel values, Word text) and the original source workbooks.

**Result: 24 of 24 checks pass after corrections.**

| # | Check performed | Source reference | Expected result | Actual result | Pass/Fail | Required correction |
|---|---|---|---|---|---|---|
| 1 | All 19 depots in dashboard, Excel and Depot Network Reference | D7a_Depot_Capacity; Depot Network Reference 2026-08-29 | 19 identical depot names | Source 19, HTML 19, Excel 19 | PASS | None |
| 1 | All 19 depots in weekly stock cover | Dashboard s3; Weekly Stock Cover sheet | 19 | 19 | PASS | None |
| 2 | Six components and total: Excel formulas equal dashboard values, all depots | Depot Readiness Scores sheet vs dashboard data | 0 differences | 0 differences | PASS | None |
| 2 | Independent re-computation from raw source (separate openpyxl script) for 5 depots | Data Pack D1, D3, D4, D4b, D5a, D6a, D6c, D7a, D8a, D8b; Q2 Service Tracker | Totals equal | Varanasi: 7.0 vs 7.00; Patna: 26.61 vs 26.61; Bengaluru: 98.81 vs 98.81; Mysuru: 56.03 vs 56.03; Nashik: 80.72 vs 80.72 | PASS | None |
| 2 | Weights 30/20/15/20/10/5 total 100% | Scoring Sheet s2 | 1.00 | 1.00 ([0.3, 0.2, 0.15, 0.2, 0.1, 0.05]) | PASS | None |
| 2 | C6 bands from Q2 tracker cases despatched/ordered | Q2 FY27 Service Tracker 2026-08-30 | 19 match | 19 match | PASS | None |
| 3 | RAG bands (80/60) and zero-component overrides | Scoring Sheet s2 rating bands | All 19 correct in HTML and Excel | 19 correct | PASS | None |
| 4 | Zone and network scores weighted by forecast cases weeks 26-33 | Scoring Sheet s2 | Network 77.59 | HTML 77.59; Excel 77.59; zones off: none | PASS | None |
| 4 | Network score is not the simple average | Scoring Sheet s2 | Weighted differs from simple mean 77.72 | 77.59 | PASS | None |
| 5 | Weekly roll: opening + receipts - forecast + shortage = closing; closing = next opening | Dashboard s3 data | 0 breaks | 0 breaks over 1552 rows | PASS | None |
| 5 | Excel weekly sheet reconciles (formula-linked openings) | Weekly Stock Cover sheet | 0 breaks | 0 breaks | PASS | None |
| 5 | Usable stock <= physical stock for every depot-family | D3 roll-forward | True for 97 rows | 97 | PASS | None |
| 6 | Eight risks: allowed categories, 1-5 scales, rating = L x I, bands | Scoring Sheet s5 | 8 valid, ranked descending | 8 valid; ratings [25, 25, 25, 20, 15, 15, 15, 12] | PASS | None |
| 7 | Every action has an active directory owner, correct limit and escalation above it | D10_Stakeholders; Policy s1, s9 | 15 actions valid | 15 actions; issues: none | PASS | None |
| 8 | Total proposed expenditure within Rs 120 lakh | Policy s1; E07 | <= 120 | Excel 95.5; HTML 95.5; Word "Rs 95.5 lakh" present: True | PASS | None |
| 8 | No proposed action shown as approved or committed | Task rule | All statuses "Proposed..." | Proposed, Proposed - awaiting MD/CFO approval, Proposed - awaiting approval, Proposed - blocked until lease signed, Proposed - escalated to MD | PASS | None |
| 9 | Plant email quantities equal Excel requirement table (plant, depot, family, cases, week) | Weekly Stock Cover requirement table | 20 lines match | 20 match; deadline 28 Sep stated: True | PASS | None |
| 9 | Depot/labour email loader numbers equal D8a required loaders weeks 30-33; bay dates match Action Register | D8a_Loaders_Weekly; Action Register A07-A09 | All match | loader mismatches: none; bay dates 30 Sep/2 Oct/5 Oct present: True | PASS | None |
| 9 | Word limits: brief <= 300, each email <= 150, method about half a page | Task brief | <=300; <=150; <=150; ~250-300 | 230; 131; 136; 262 | PASS | None |
| 10 | MD brief figures agree with dashboard and registers | Dashboard s1-s4; Excel | 16 figures found | 16 found; missing: none | PASS | None |
| 10 | Brief top three risks equal ranked register R01-R03 | Risk Register | Pithampur, Patna, Varanasi | R01 Pithampur, R02 Patna, R03 Varanasi | PASS | None |
| 11 | Missing, provisional and corrected figures disclosed in all three deliverables | Data Validation Log; dashboard s5; Word s1/s4 | Each type present; Word names gaps | HTML {'Duplicated': 2, 'Corrected': 17, 'Missing': 5, 'Provisional': 1, 'Flagged': 6, 'Verified': 2}; Excel rows 41; Word mentions gaps: True | PASS | None |
| 11 | No missing value replaced by zero (C6 provisional, excluded lines named) | Scoring Sheet s2 last line | Excluded lines listed with original values | DV register lists DSP-0096/97/98 and Patna 5,200 line with originals | PASS | None |
| 8 | Excel recalculates with zero formula errors | LibreOffice recalculation | 0 errors | 9827 formulas, 0 errors | PASS | None |

## Discrepancies found during the audit and corrected

| Found | Correction | Files regenerated |
|---|---|---|
| Risk mitigations cited old action numbers (e.g. Guwahati express shown as A10, reefer as A11) after the action list was re-ordered | Re-linked every risk mitigation to the final action IDs (A01-A15) | Dashboard, Excel |
| Depot email asked for bay capacity confirmation on 25 Sep, the same day the plan goes to the MD | Moved to 28 Sep | Word |
| Dashboard tables: sticky header row hid the first data row (Varanasi missing from view); shortage badge read 'Red' instead of 'Short' | Header fixed; badge relabelled | Dashboard |
| Override text for Mysuru read 'cap at Amber (no change)' though Mysuru is Red | Reworded to 'Amber cap applies; score already Red' | Dashboard, Excel |

## Open items that remain provisional (not failures: disclosed in all three files)

- Patna OIL-SF-1L week-27 plan line of 5,200 cases breaks the 1,910 lane maximum and is excluded. Patna stays Red whether it is counted at 0, 1,910 or 5,200 (totals 26.6 / 29.0 / 34.6).
- DSP-0096 (Coimbatore, 1,800 cases) has no goods receipt; DSP-0097 and DSP-0098 break lane maxima. None is counted.
- Q2 fill rates cover weeks 14-22 only; C6 and the rebate exposure are provisional.
- Varanasi stock held at Lucknow is not quantified; Varanasi and Lucknow C1/C3 are provisional.
- Temporary bay sizes (cases) are not in D7b, so the bays cannot be proven to absorb the projected overflow (e.g. Patna 1,381 cases in week 28).
- Received (GRN) lots carry no shelf-life field; assumed made on dispatch date. No usable quantity changes under this assumption.

## Interpretation choices (documented; RAG unchanged under the alternative)

- C5 lease cap applied after deductions (cap-first gives Varanasi 5.0 instead of 7.0 total; still Red).
- C1 counts Confirmed Pithampur week-29 lines (C1 definition); excluding them changes no RAG.
- C4 ignores Sahyog commitments after 25 Oct (Policy s6); relying on the agency email instead changes no RAG.
- Band edges applied to unrounded values (e.g. Bhubaneswar C4 0.9998 scores 70; Hyderabad Snacking 1.0998 scores 80).