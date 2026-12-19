**Independent Checking Engineer Review 3 (Consistency and Documentation) Complete.** All calculations have been re-run from scratch, verified for absolute quantitative consistency across all project files, deliverables, and checklists, and confirmed for full compliance with governing codes, input source attribution, assumptions, and output packaging.

### Summary of Deliverable Path
- **`output/CFDME-2025-041_validation_memo.docx`**: Formal technical validation memorandum providing the required Section 7 text for the Phase 1 draft report (CFDME-2025-041 Phase 1 Report rev B), complete error roll-up, comparative diagnostics, rework disposition, wildfire scope limitations, certified rating impact, stamp language, peer review checklist disposition, and ready-to-send text for Bianca Rennert.

### Key Results & Engineering Roll-Up
- **Simulation Prediction ($S$)**: **$131\text{ min}$** (time at which maximum unexposed surface temperature over the steel tie reaches the ASTM E119 single-point threshold of $202.0\text{ \textdegree{}C}$ absolute / $181.0\text{ \textdegree{}C}$ rise above $21.0\text{ \textdegree{}C}$ initial ambient).
- **Certified Experimental Value ($D$)**: **$118\text{ min}$** (governing single-point endurance from Red Butte Report RBFMT-25-0918 and Ironwood Certification Memo IWFPE-CERT-25-0374, reached at thermocouple 6 over the tie course).
- **Model Error ($E = S - D$)**: **$+13\text{ min}$** (positive sign denotes simulation over-predicts endurance by $13\text{ min}$).
- **Validation Uncertainty ($u_{val}$)**: **$\pm 9\text{ min}$** (combined via root-sum-square: $u_{num} = \pm 4\text{ min}$ numerical, $u_{inp} = \pm 6\text{ min}$ input, $u_{exp} = \pm 5\text{ min}$ experimental; $\sqrt{4^2 + 6^2 + 5^2} = \sqrt{77} = \pm 8.77\text{ min}$, rounded to whole minutes as $\pm 9\text{ min}$).
- **Primary Acceptance Criterion ($10\%\text{ of }D$)**: **$11.8\text{ min}$** ($0.10 \times 118\text{ min}$). Comparing model error: $|E| = 13\text{ min} > 11.8\text{ min}$ $\rightarrow$ **Not Met** (exceeds allowable tolerance by $1.2\text{ min}$).
- **Secondary Uncertainty Comparison**: $|E| = 13\text{ min} > u_{val} = 9\text{ min}$ $\rightarrow$ Discrepancy exceeds the measurement-plus-model scatter floor and is resolved as an actionable model error.
- **Largest Cleared Prediction**: **$129\text{ min}$** (maximum simulation prediction $S$ satisfying $|S - D| \le 11.8\text{ min}$).
- **Temporal Separation Comparison**: Test = $45\text{ min}$ ($163 - 118\text{ min}$); Run = $46\text{ min}$ ($177 - 131\text{ min}$); Delta = $+1\text{ min}$.
- **Thermal Spread at Governance Comparison**: Test = $85\text{ \textdegree{}C}$ ($181 - 96\text{ \textdegree{}C}$ rise); Run = $91.2\text{ \textdegree{}C}$ ($202.1 - 110.9\text{ \textdegree{}C}$ absolute / rise); Delta = $+6.2\text{ \textdegree{}C}$.
- **Disposition on Bianca's Figure ($D_{revised} = 129\text{ min}$)**: **Rejected** per CFDME Validation Procedure rev 2 §6. Client-amended test values transmitted informally via email and spreadsheet are inadmissible as $D$ without a reissued laboratory report from Red Butte bearing an amendment sequence (`-R1`) and an updated calibration certificate. If substantiated by the lab, $D = 129\text{ min}$ would clear the $120\text{ min}$ threshold and upgrade the certified rating from 1-hour to 2-hour.

### Governing Codes & Standards
- **ASME V&V 20-2009 (R2016)**: Standard for Verification and Validation in CFD and Heat Transfer.
- **ASTM E119-24**: Standard Test Methods for Fire Tests of Building Construction and Materials (time-temperature curve and thermal transmission criteria).
- **CFDME Validation Procedure rev 2 (CFDME-QA-VAL-002)**: Firm validation QA procedure (model error formulation, uncertainty combination, acceptance criteria, source of $D$ rules, wildfire scope limitations, and stamp boundary).
- **CFDME QA Verification Standard rev 3 (CFDME-QA-VS-MR)** & **CFDME Modeling Standards - Fire & Buoyant Flows rev 4**: Governing conjugate thermal modeling and steel tie treatment (§6).
- **ASCE 7-22**: Governing wind loads (Chapters 26 & 27), cited in the structural wind-load basis memo.

### Main Assumptions
1. Companion simulation time-step outputs in `E119_companion_sim_results.csv` accurately represent the transient thermal response sampled at 1-minute intervals.
2. Client-amended thermal data transmitted without formal testing laboratory reissuance (Red Butte `-R1` report) and calibration authority certification are strictly inadmissible as $D$ per firm QA rules.
3. Conjugate thermal material properties for siliceous concrete and 9-gauge galvanized steel follow firm modeling standard reference tables with temperature dependence enabled.