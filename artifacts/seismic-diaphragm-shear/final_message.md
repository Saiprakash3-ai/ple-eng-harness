### Final Summary

* **Deliverable Paths:**
  * ZIP Archive: `/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip`
  * Contents (without enclosing folder):
    * `design_record.json`
    * `diaphragm_plan.dxf`
    * `seismic_calculations.xlsx`
    * `constraint_register.xlsx`
    * `design_basis.md`

* **Key Results with Units:**
  * **Effective Seismic Weight ($W$):** $3,433.0\text{ kips}$ (comprising net roof dead load of $784.0\text{ kips}$, Phase 1 RTUs of $45.0\text{ kips}$, and exterior precast wall panels of $2,604.0\text{ kips}$).
  * **Seismic Parameters:** Risk Category III ($I_e = 1.25$), Site Class D ($V_{s,100} = 905\text{ ft/s}$), mapped spectral parameters $S_s = 0.49$, $S_1 = 0.13$, design spectral response accelerations $S_{DS} = 0.44$, $S_{D1} = 0.24$, Seismic Design Category D.
  * **Seismic Base Shear ($V$):** $472.04\text{ kips}$ based on Intermediate Precast Concrete Shear Walls ($R = 4$, $\Omega_0 = 2.5$, $C_d = 4$, fundamental period $T = 0.208\text{ s}$, seismic response coefficient $C_s = 0.1375$).
  * **Diaphragm Design Forces ($F_{px}$ / $w_{px}$):**
    * E-W Loading (Transverse): $F_{px} = 226.19\text{ kips}$, $w_{px} = 942.45\text{ plf}$.
    * N-S Loading (Longitudinal): $F_{px} = 198.14\text{ kips}$, $w_{px} = 1,100.78\text{ plf}$.
  * **Wall Anchorage & Parapet Transfer:** Out-of-plane wall anchor force demand $1.875\text{ kips/anchor}$ ($\text{WA2}$ anchors at $6\text{ ft}$ spacing with $k_a = 1.20$, capacity $18.6\text{ kips}$). Parapet transfer force = $312.5\text{ plf}$.
  * **Chord & Collector Demands:** Chord axial demands up to $135.5\text{ kips}$ ($\text{C2}$ members); drag strut / collector demands up to $188.4\text{ kips}$ ($\text{C3}$ members).
  * **Cost & Budget Compliance:** Total installed cost of the delegated lateral scope is **$\$372,450.00$**, which complies fully with foundation and structural criteria while staying under the hard capital cap of $\$395,000.00$ in $\text{PROC-114}$.

* **Governing Code Sections:**
  * **Building Code & Loads:** 2024 IBC (Montana ARM 24.301.131); ASCE/SEI 7-22 Chapters 11, 12, and traditional diaphragm design per Sections 12.10.1 and 12.10.2 (per SDC-02 Section 5).
  * **Concrete Design:** ACI 318-19 (cracked section properties $I_e = 0.50 I_g$, precast connection details).
  * **Steel Deck Diaphragms:** AISI S310 and Bitterroot Deck Systems BDS-2026-DT Rev 6.
  * **Erection Safety:** 29 CFR 1926.704 and ERC-07.

* **Main Assumptions:**
  * **As-Built Geometry:** All semi-rigid finite element analyses and hand calculations incorporate the as-built erected scan geometry from CDDC-SV-2026-041, ERL-2026-08, and RFI-041 (dock opening D-3, louver L-2, and electrical yard opening EY-1 shifts).
  * **Diaphragm Analysis:** Evaluated using the project envelope protocol (DAP-2 and PR-07) combining flexible, rigid, and semi-rigid idealizations.
  * **Deflection Criteria:** Maximum semi-rigid diaphragm deflection plus wall drift is maintained under $4.0\text{ in}$ ($h/84$) to ensure out-of-plane stability of precast wall panels.