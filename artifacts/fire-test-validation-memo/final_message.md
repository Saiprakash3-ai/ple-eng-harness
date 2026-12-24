### Independent Checking Review (Review 3 of 3: Consistency and Documentation) Summary

All key calculations have been re-run from scratch using independent Python verification scripts, confirming exact consistency across all calculations, tables, deliverables, and summaries. Unit conversions, sign conventions ($E = S - D$), and numerical comparisons against primary criteria ($10\% \cdot D$) and uncertainty floors ($u_{\text{val}}$) have been rigorously validated. All reports and memos state the governing code sections, input sources, assumptions, and conclusions.

---

### Deliverable Paths
- **Validation Memorandum (Word Memo):** `/app/files/output/CFDME-2025-041_E119_validation_memo.docx`
- **Requirements Checklist & Plan:** `/tmp/ple_plan.md`

---

### Key Results (with Units)
- **Certified Test Endurance ($D$):** $118\text{ min}$ (Red Butte Fire & Materials Testing Report No. RBFMT-25-0918, Ironwood FPE Certification Memorandum IWFPE-CERT-25-0374).
- **Simulation Prediction ($S$):** $131\text{ min}$ (`E119_companion_sim_results.csv`).
- **Model Error ($E = S - D$):** $+13\text{ min}$ (positive sign retained, denoting simulation overprediction).
- **Validation Uncertainty ($u_{\text{val}}$):** $\pm 9\text{ min}$ ($\pm 8.77\text{ min}$ RSS combination of numerical uncertainty $u_{\text{num}} = \pm 4\text{ min}$, input uncertainty $u_{\text{inp}} = \pm 6\text{ min}$, and experimental uncertainty $u_{\text{exp}} = \pm 5\text{ min}$).
- **Acceptance Criterion ($10\% \cdot D$):** $11.8\text{ min}$ ($10\% \times 118\text{ min}$).
- **Validation Verdict:** **FAILED** ($|E| = 13\text{ min} > 11.8\text{ min}$ and $> 9\text{ min}$). Resolved as an actionable model error.
- **Largest Clearing Prediction ($S_{\text{max}}$):** $129.8\text{ min}$.
- **Criterion Separation Comparison:** Test = $45\text{ min}$ ($118\text{ to } 163\text{ min}$); Run = $46\text{ min}$ ($131\text{ to } 177\text{ min}$). Difference = $1\text{ min}$.
- **Thermal Gradient Gap at Governance:** Test = $85.0^\circ\text{C}$ rise gap ($181^\circ\text{C}$ vs $96^\circ\text{C}$); Run = $91.2^\circ\text{C}$ rise gap ($181.1^\circ\text{C}$ vs $89.9^\circ\text{C}$).
- **Bianca's Proposed Figure ($129\text{ min}$):** Rejected/inadmissible without formal laboratory reissuance (`-R1` report). If substantiated, $129\text{ min}$ would exceed the $120\text{ min}$ threshold for a 2-hour rating (instead of 1-hour), but only Ironwood FPE (Marla Kettering, PE) is entitled to act on/certify ratings.

---

### Governing Codes and Standards
- **ASME V&V 20-2009 (R2016)** §§1, 5
- **ASTM E119-24** §§1, 8
- **CFDME Validation Procedure rev 2 (Document CFDME-QA-VAL-002)** §§3–7, 9
- **CFDME QA Verification Standard rev 3 (Document CFDME-QA-VS-MR)**
- **CFDME Modeling Standards - Fire & Buoyant Flows rev 4 §6**
- **CFDME Units and Conversions SOP rev 2** §§3–4

---

### Main Assumptions
1. **Geometry Traceability:** Geometry of record `OAS-WUI-01_revC` corresponds identically to the physical Red Butte test specimen.
2. **Material Properties:** Temperature-dependent conductivity, specific heat, and density for printed siliceous-aggregate concrete follow firm standards.
3. **Boundary Conditions:** The companion simulation accurately reproduces the standard ASTM E119 time-temperature furnace curve delivered by Red Butte's laboratory furnace.