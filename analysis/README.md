# Festival Readiness Plan - calculation scripts

Reproducible pipeline behind the deliverables in `../deliverables/`. Source files are read from the project folder (`/mnt/project-files/`).

| Script | Stage | What it does |
|---|---|---|
| `engine.py` | 3-5 | Data validation register, forecast, stock roll-forward, readiness scores C1-C6, weekly stock flows |
| `plan.py` | 4-6 | Sensitivities, shortage summaries, risk register, action register, budget, supply requirement |
| `verify.py` | 4 | Independent re-computation of depot scores (openpyxl only, no shared code) |
| `build_dashboard.py` / `build_xlsx.py` / `build_docx.py` | 7-9 | Generate the three deliverables |
| `audit.py` | 10 | Independent audit of the delivered files against the sources |

Run order: `python3 plan.py && python3 -I verify.py Varanasi Patna Bengaluru Mysuru Nashik > verify_out.json && python3 build_dashboard.py && python3 build_xlsx.py && python3 build_docx.py && python3 audit.py` (scripts write intermediates to `/tmp/work`).
