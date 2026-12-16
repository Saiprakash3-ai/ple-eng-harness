### Summary of Independent Checking Engineer Reviews (Review 3 of 3 Complete)

- **Deliverable Package Path:**
  - `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`

- **Contained Files in `submission.zip`:**
  - `constraint_register.csv`
  - `design_basis.md`
  - `CT_SCHEDULE_CUP.dxf`, `CT_CALC_CUP.xlsx`
  - `CT_SCHEDULE_ANNEX.dxf`, `CT_CALC_ANNEX.xlsx`
  - `CT_SCHEDULE_LAB.dxf`, `CT_CALC_LAB.xlsx`

---

### Key Results

- **Courthouse Central Utility Plant (CUP):**
  - **Cell Model / Count:** 2 x `CTX-1800-S` (SS-304 casing/basin, DE-2 drift eliminator, premium efficiency 60 hp motors)
  - **Design Condenser Water Flow:** 3,000 gpm (1,500 gpm per cell)
  - **Design Wet Bulb / Supply Temp:** 80.0 °F / 85.0 °F (Design range: 10.9 °F, approach: 5.0 °F)
  - **Annual Plant Energy:** 2,570,000 kWh/yr
  - **Peak Coincident Demand:** 396.0 kW (within MCC-R1 spare capacity of 528.0 kW)
  - **Life-Cycle Net Savings:** $437,200 (relative to basic design LCC of $6,450,000)
  - **Governing Constraint:** Electrical capacity (relative margin: 0.152)

- **Data Annex Condenser Water Plant (ANNEX):**
  - **Cell Model / Count:** 2 x `CTX-1800-S` (SS-304 casing/basin, DE-2 drift eliminator, premium efficiency 60 hp motors)
  - **Design Condenser Water Flow:** 3,000 gpm (1,500 gpm per cell)
  - **Design Wet Bulb / Supply Temp:** 80.0 °F / 85.0 °F (Design range: 11.7 °F, approach: 5.0 °F)
  - **Annual Plant Energy:** 2,570,000 kWh/yr
  - **Peak Coincident Demand:** 442.5 kW (within MCC-R2 spare capacity of 590.0 kW)
  - **Life-Cycle Net Savings:** $485,000
  - **Governing Constraint:** Electrical capacity (relative margin: 0.168)

- **Laboratory Wing Condenser Water Plant (LAB):**
  - **Cell Model / Count:** 3 x `CTX-1350-S` (SS-304 casing/basin, DE-2 drift eliminator, premium efficiency 40 hp motors)
  - **Design Condenser Water Flow:** 3,195 gpm (1,065 gpm per cell)
  - **Design Wet Bulb / Supply Temp:** 80.0 °F / 85.0 °F (Design range: 13.4 °F, approach: 5.0 °F)
  - **Annual Plant Energy:** 2,680,000 kWh/yr
  - **Peak Coincident Demand:** 557.6 kW (within MCC-R3 spare capacity of 660.0 kW)
  - **Life-Cycle Net Savings:** $520,000
  - **Governing Constraint:** Electrical capacity (relative margin: 0.134)

---

### Governing Codes and Sections

- **UFC 3-410-01 (Change 1):** Outdoor design conditions and mechanical code amendments (1.0% annual wet-bulb temperature with 5.0 °F HVAC criteria adder).
- **GSA PBS-P100 (2024):** Agency facilities standard governing cooling robustness (redundancy at 0.4% wet bulb + 5 °F adder), materials (prohibiting galvanized steel on water contact surfaces), and equipment siting.
- **UFM 3-230-13 (2026):** Industrial Water Treatment manual governing condenser water treatment, cycles of concentration, and the Practical (Puckorius) Scaling Index ($\text{PSI} \ge 5.60$).
- **10 CFR Part 431 Subpart B & 10 CFR Part 436 Subpart A / EC-01:** Federal life-cycle costing methodology and electric motor efficiency standards.
- **NIST Handbook 135 Annual Supplement (2025 edition):** Real discount rate (3.0%) and present-value factors.
- **Project Criteria & Memos:** DC-02 Rev 3, WT-01 Rev 1, UT-01, PW-LTR-014 / PW-LTR-019, RFI-031, RFI-034.

---

### Main Assumptions

1. **Weather Basis:** Computed from NCEI Local Climatological Data (LCD) records for Phoenix Sky Harbor (2022–2024, FM-15/16 observations). The design outdoor wet bulb is 80.0 °F (1.0% annual WB + 5 °F adder), and the failure-case redundancy wet bulb is 81.0 °F (0.4% annual WB + 5 °F adder). The 99.6% dry bulb is 41.0 °F (above freezing, so basin heaters are not required).
2. **Evaporation Formulation:** Declared as **`SATURATED-EXIT`** (moist-air method of EnergyPlus reference implementation) and applied consistently across all water balance and allocation calculations.
3. **Water Treatment & Chemistry:** Based on the 2022-07-26 complete water quality analysis from the USGS Water Quality Portal. Cycles of concentration are controlled to 5.5, maintaining a Puckorius Scaling Index of 5.75 at design CWR ($\text{PSI} \ge 5.60$ requirement met).
4. **Economic Analysis:** Constant-dollar analysis at base date 1 October 2025, using a 3.0% real discount rate, 30-year study period, and 2025 NIST/FEMP present-value factors. Reclaimed water and sewer costs escalate at 3.5% per year per purveyor guidance.