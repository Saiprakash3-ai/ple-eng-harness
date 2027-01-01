# Final Engineering Summary — Low-Voltage Wire Schedule & Package Design
**Building 4210, Consolidated Support Facility (Project P-4210)**
**Independent Checking Engineer Review 3 — Complete & Verified**

---

### Deliverable Paths (`output/submission.zip`)
The final verified package is filed at:
- `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`

Inside the zip archive (all verified for schema compliance and data integrity):
1. `wire_schedule.csv`
2. `E-621_wire_schedule.dxf`
3. `calc_book.xlsx`
4. `design_basis.md`
5. `constraint_register.xlsx`

---

### Key Results & Engineering Metrics
- **Total Conductor Length**: 30,672.0 ft of copper XHHW-2 building wire.
- **Total Installed Cost**: **$205,333.30** (material + labor, with the 6% campus quantity break discount correctly applied).
- **Service Entrance (SE-1)**: Sized to MSB-1 main bus ampacity (2,000 A) using 4 parallel sets of **500 kcmil** copper conductors in duct bank DB-1.
- **Project Standardization**: Exactly 5 distinct phase conductor sizes larger than #1 AWG (`1/0`, `3/0`, `250 kcmil`, `350 kcmil`, and `500 kcmil`), fully compliant with NSA-WR EDS-26 Rev 4 Section 3.4.2.
- **Voltage Drop Performance**: 
  - All individual feeder circuits meet $\le 3.0\%$.
  - All branch circuits meet $\le 3.0\%$.
  - All cumulative voltage drops from the T-1 secondary lugs (point of government ownership) to the load meet $\le 5.0\%$ (maximum observed cumulative voltage drop is $4.97\%$ on circuit B-05).

---

### Governing Code Sections & Standards
- **Codes of Record**: UFC 1-200-01 (DoD Building Code, Change 4), IBC 2024, NFPA 70 (NEC 2023), UFC 3-501-01 (Electrical Engineering), UFC 3-520-01 (Interior Electrical Systems), and NSA-WR Electrical Design Standard EDS-26 Rev 4.
- **Environmental Parameters**: NOAA Station Record USW00003145 (Outdoor Design Dry-Bulb $42^\circ\text{C}$); NSA-WR EDS-26 / M-501-C (Roof ambient $46^\circ\text{C}$, Earth ambient $27.45^\circ\text{C}$, Solar irradiance $1030\text{ W/m}^2$); GEO-4210-T Geotechnical Thermal Resistivity Report (Fluidised thermal backfill thermal resistivity $0.60\text{ K}\cdot\text{m/W}$).

---

### Main Assumptions
1. **Voltage Drop Starting Point**: Calculations commence at the T-1 secondary service transformer lugs (point of government ownership) per the WRPU service letter and UFC 3-501-01 paragraph 3-2.7.4.2, accumulating across step-down transformers without resetting for 480Y/277V to 208Y/120V transformations.
2. **Thermal Environment**: Underground duct banks are evaluated using the Neher-McGrath formulation at 100% load factor with fluidised thermal backfill ($0.60\text{ K}\cdot\text{m/W}$). Outdoor roof cable tray runs (CT-R1) incorporate solar heating gain ($1030\text{ W/m}^2$) and roof ambient temperature ($46^\circ\text{C}$).
3. **Conductor Material & Terminations**: All phase conductors, neutrals, and equipment grounding conductors are specified as copper (CU) with 90°C XHHW-2 insulation, derated against 75°C terminal temperature rating limitations per NEC 110.14(C).