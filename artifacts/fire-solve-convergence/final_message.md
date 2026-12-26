**Final Consistency & Documentation Review Summary (Review 3 of 3 Completed):**
* **Deliverable Path:** `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` (Signed engineering disposition on Attempt 3 steady solve, dated **10/10/2025**).

---

### Key Results & Engineering Summary with Units

1. **Attempt 3 Residual Plateau & Plume Dynamics:**
   * **Residual Plateau:** Initial velocity residuals ($U_x$) stalled in the band $3.00 \times 10^{-4}$ to $8.00 \times 10^{-4}$; pressure residuals plateaued in the band $2.00 \times 10^{-5}$ to $3.00 \times 10^{-5}$ over iterations 400 to 800.
   * **Frequency & Period (Theory vs. Run):** Cetegen-Ahmed correlation ($f = 1.5 \cdot D^{-1/2} \text{ Hz}$) yields theoretical frequency $f = 0.87 \text{ Hz}$ ($0.8660 \text{ Hz}$) and period $T = 1.15 \text{ s}$ ($1.1547 \text{ s}$) for the $3.00 \text{ m}$ front fuel segment ($D = 3.00 \text{ m}$). Attempt 3 recovered $T = 1.15 \text{ s}$ ($0.87 \text{ Hz}$), representing a closeness of **$0.41\%$ difference**.
   * **Plume Behavior:** Centerline monitor probes (Probe 0) recorded sustained physical oscillations of $\sim 40.00 \text{ K}$ peak-to-peak on temperature and $\sim 2.40 \text{ m/s}$ on vertical velocity ($U_z$).

2. **Existence of Steady Solution & Setup Audit:**
   * **Steady Solution:** **No steady solution exists** for buoyant reacting fire plumes. Unsteady puffing instability results in convergence stalling and residual limit cycling under steady RANS/SIMPLE solvers.
   * **Delivered Setup Non-Conformances:** Mulshi's Attempt 3 violated **CFD Modeling Standards — Fire & Buoyant Flows (rev 4)** by attempting a steady RANS solve (`rhoSimpleFoam` / SIMPLE outer loop) and improperly inheriting high-altitude non-reacting aerodynamic parameters ($\rho = 0.40 \text{ kg/m}^3$, $T = 223.00 \text{ K}$, $p = 26,500.00 \text{ Pa}$) from the Dry Wash Aerospace parent case (`CFDME-2024-018`), violating **Fire Standards §7 (Cross-Regime Transfer)**.

3. **Authorized Transient LES Production Run Specification:**
   * **Time-Control Block:** `application fireFoam;`, `adjustTimeStep yes;`, `maxCo 0.90;`, `maxDeltaT 0.01 s;`, `writeControl adjustableRunTime;`, `writeInterval 0.0460 s;` (guaranteeing exactly 25.00 samples per puffing period), `endTime 33.00 s;` (10.00 s initial transient clearance + 20.00 puffing periods / 23.00 s stationary sampling window).
   * **Mesh Verification:** Fine grid (`case_fine`, OAS-WUI-01_revC, background $dx = 0.50 \text{ m}$, $11,196,000$ cells). Verification confirms LES resolution acceptance per **QA Verification Standard rev 3 §5** ($D^*/dx = 7.52 \approx 7.50$ within $5.00$–$10.00$ band; Pope resolved-TKE fraction $k_{\text{res}}/(k_{\text{res}}+k_{\text{sgs}}) = 0.84 = 84.00\% \ge 80.00\%$). GCI is excluded as it is prohibited for LES.
   * **Inlet Defining Settings:** `atmBoundaryLayerInletVelocity` ($U_{\text{ref}} = 8.00 \text{ m/s}$ at $Z_{\text{ref}} = 6.10 \text{ m}$ / $20\text{ ft}$, roughness $z_0 = 0.03 \text{ m}$, displacement $d = 0.00 \text{ m}$, flowDir vector for $240^\circ$ and $270^\circ$, with matching `atmBoundaryLayer*` turbulence fields for $k$ and $\epsilon$).

4. **Cost & Wall-Clock Projections (Marguerite Falk Basis):**
   * **Projection Basis:** Solver wall clock scales linearly with simulated physical time based on the Fine grid run of record ($40.00 \text{ s}$ simulated time in $5\text{h } 45\text{m} / 345.00 \text{ min} / 20,700.00 \text{ s}$, establishing an operational rate of $517.50 \text{ s}$ wall clock per $1.00 \text{ s}$ simulated time).
   * **Single Authorized Case ($33.00 \text{ s}$):** **`4h 45m`** ($284.63 \text{ minutes}$).
   * **Full SOW Matrix (6 Cases):** **`28h 28m`** ($1,707.75 \text{ minutes}$ / $28.46$ solver hours).
   * **Attempt 3 Consumption & Utility:** Attempt 3 consumed **`6h 41m`** ($401.00 \text{ minutes}$) for 800 pseudo-iterations ($40.88\%$ more than a full transient production run) without achieving convergence. The Fine mesh and geometry are retained and fully usable, but the steady RANS solver state is discarded.

---

### Governing Code Sections & Standards
* **CFD Modeling Standards — Fire & Buoyant Flows (rev 4):** §3.6 (forbidden steady solvers), §4 (transient puffing frequency $f = 1.5 \cdot D^{-1/2}$, adaptive time-stepping, write interval $\ge 25$ samples/period, $\ge 20$ puffing periods end time), §7 (cross-regime transfer prohibition without physics rebuild).
* **QA Verification Standard — Mesh & Resolution (rev 3):** §4 (GCI prohibition for LES), §5 (LES resolution acceptance $5 \le D^*/dx \le 10$ and Pope resolved-TKE $\ge 80\%$).
* **Units and Conversions SOP (rev 2):** Internal SI discipline and unit-in-every-cell compliance.
* **ASME V&V 20-2009 / Validation Procedure rev 2:** $E = S - D$ formulation and combined $u_{\text{val}}$.
* **ASCE 7-22 & ASTM E119:** Structural wind pressure and Red Butte assembly rating anchor context.

### Main Assumptions
1. Solver wall clock scales linearly with simulated physical time for a fixed mesh, solver stack, and core count per Marguerite Falk's firm memorandum.
2. The authorized production run requires $33.00 \text{ s}$ of total physical simulated time ($10.00 \text{ s}$ initial transient clearance plus $20.00$ puffing periods / $23.00 \text{ s}$ stationary averaging window).
3. The Fine mesh and geometry generated for Attempt 3 are physically well-formed and valid for transient LES production, but the steady RANS solution state cannot be initialized into reacting fire LES cases per firm cross-regime rules.