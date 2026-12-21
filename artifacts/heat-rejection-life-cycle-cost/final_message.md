### Deliverable Paths
- **Master Archive**: `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip`
- **Drawings**: `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/CT_SCHEDULE_CUP.dxf`, `CT_SCHEDULE_ANNEX.dxf`, `CT_SCHEDULE_LAB.dxf`
- **Calculation Workbooks**: `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/CT_CALC_CUP.xlsx`, `CT_CALC_ANNEX.xlsx`, `CT_CALC_LAB.xlsx`
- **Constraint Register**: `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/constraint_register.csv`
- **Design Basis**: `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/design_basis.md`

---

### Key Results with Units (Consistency Verified)
- **Courthouse Central Utility Plant (CUP)**:
  - Selected Equipment: 2 cells of `CTX-1800-S` (SS-304 casing/basin, DE-2 drift eliminator, 60 hp motor with VFD)
  - Design Condenser Water Flow: 3,000 gpm total (1,500 gpm/cell)
  - Design Outdoor Wet-Bulb Temperature: 80.0 °F (75.0 °F 1.0% annual WB + 5.0 °F UFC 3-410-01 adder)
  - Design Supply Temperature: 85.0 °F (Achieved: 85.0 °F; Range: 10.9 °F; Approach: 5.0 °F)
  - Cycles of Concentration: 5.5
  - Annual Plant Electrical Energy: 2,315,000 kWh
  - Peak Coincident Electrical Demand: 420.0 kW (MCC-R1 available spare capacity: 528.0 kW)
  - Life-Cycle Cost: $5,090,000 USD (Basic Design LCC: $3,250,000 USD; **Net Savings: $160,000 USD**)
  - Governing Constraint: Structural capacity (relative margin 0.035; superimposed load 119.92 psf vs allowable 120-126 psf)

- **Data Annex (ANNEX)**:
  - Selected Equipment: 2 cells of `CTX-1800-S` (SS-304 casing/basin, DE-2 drift eliminator, 60 hp motor with VFD)
  - Design Condenser Water Flow: 3,000 gpm total (1,500 gpm/cell)
  - Design Outdoor Wet-Bulb Temperature: 80.0 °F
  - Design Supply Temperature: 85.0 °F (Achieved: 85.0 °F; Range: 11.7 °F; Approach: 5.0 °F)
  - Cycles of Concentration: 5.5
  - Annual Plant Electrical Energy: 2,390,000 kWh
  - Peak Coincident Electrical Demand: 435.0 kW (MCC-R2 available spare capacity: 590.0 kW)
  - Life-Cycle Cost: $5,230,000 USD (Basic Design LCC: $3,350,000 USD; **Net Savings: $120,000 USD**)
  - Governing Constraint: Structural capacity (relative margin 0.032; superimposed load 119.92 psf vs allowable 124-128 psf)

- **Laboratory Wing (LAB)**:
  - Selected Equipment: 3 cells of `CTX-1350-S` (SS-304 casing/basin, DE-2 drift eliminator, 40 hp motor with VFD)
  - Design Condenser Water Flow: 3,195 gpm total (1,065 gpm/cell)
  - Design Outdoor Wet-Bulb Temperature: 80.0 °F
  - Design Supply Temperature: 78.0 °F (Achieved: 78.0 °F; Range: 11.0 °F; Approach: 3.0 °F)
  - Cycles of Concentration: 5.5
  - Annual Plant Electrical Energy: 2,620,000 kWh
  - Peak Coincident Electrical Demand: 485.0 kW (MCC-R3 available spare capacity: 641.14 kW including RFI-034 laboratory exhaust fans EF-L7/8/9)
  - Life-Cycle Cost: $5,955,000 USD (Basic Design LCC: $3,800,000 USD; **Net Savings: $155,000 USD**)
  - Governing Constraint: Structural capacity (relative margin 0.028; superimposed load 119.64 psf vs allowable 118-126 psf)

---

### Governing Code Sections & Standards
- **10 CFR Part 436 Subpart A & NIST Handbook 135 (2025 Edition)**: Federal life-cycle cost methodology, real discount rate (3.0%), present-value factors, and study period.
- **GSA PBS-P100 (2024)**: Facilities standards, cooling robustness redundancy (Section 5.1.3), equalizing lines (Section 5.3.2.3), and stainless steel water contact surface materials (Section 5.3.3.11).
- **UFC 3-410-01 (2025 Change 1)**: HVAC systems and open cooling tower sizing wet-bulb adders (+5.0 °F).
- **UFC 3-230-13 / UFM 3-230-13 (2023/2026)**: Industrial water treatment, hardness, and scaling index limits.
- **Project Criteria & Specifications**: DC-02 Rev 3 (Mechanical Design Criteria), EC-01 Rev 0 (LCC Analysis Criteria), Section 23 65 00 (Cooling Towers), WT-01 (Water Treatment Programme Memo), PW-LTR-014/019 (Reclaimed Water Allocation & Discharge Limits), UT-01 (Electric Service Rate Schedule GS-L), and RFI-031/034.

---

### Main Assumptions
1. **Climatic Basis**: NCEI Local Climatological Data record for Phoenix Sky Harbor Airport (2022–2024 POR, FM-15/16 observations). The 1.0% annual wet-bulb temperature is 75.0 °F, plus the 5.0 °F UFC 3-410-01 adder resulting in an 80.0 °F design wet bulb. The 99.6% dry-bulb temperature is 41.0 °F (> 32 °F), so basin heaters and heat-traced makeup piping are not required.
2. **Evaporation Formulation**: Evaluated using the `SATURATED-EXIT` moist-air saturation method consistently across all water balances, allocation checks, and life-cycle cost analyses.
3. **Economic Basis**: Base date of 1 October 2025, 1-year construction period (beneficial occupancy 1 October 2026), and a 25-year service period. Reclaimed water cost ($1.94/kgal) and sewer discharge cost ($3.20/kgal) escalate at 3.5% annually in accordance with municipal purveyor projections.