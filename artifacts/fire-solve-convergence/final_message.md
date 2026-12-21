### Final Summary & Review Report (Consistency and Documentation Review)

#### 1. Deliverable Paths
- **Technical Disposition Note:** `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` (Word document (.docx) on firm letterhead, signed and dated 10/10/2025, complete with reviewer/P.E. stamp blocks and boundary language).
- **Requirements & Plan Checklist:** `/tmp/ple_plan.md`

#### 2. Key Results with Units
- **Attempt 3 Residual Plateau (`log.solve_20251009_attempt3.txt`):** Velocity ($U_x$) initial residuals stalled in the band $3.00\times 10^{-4}$ to $8.00\times 10^{-4}$; pressure ($p$) initial residuals stalled in the band $2.00\times 10^{-5}$ to $3.00\times 10^{-5}$.
- **Plume Frequency and Period (Theoretical):** Derived from the Cetegen–Ahmed correlation ($f = 1.5 \cdot D^{-1/2}$) for $D = 3.00\text{ m}$:
  - Frequency: **$0.87\text{ Hz}$** ($0.8660\text{ Hz}$)
  - Period: **$1.15\text{ s}$** ($1.1547\text{ s}$)
- **Attempt 3 Observed Behaviour:** Probe 0 ($T$ and $U_z$) oscillations matched a period of **$1.15\text{ s}$**, with ~40.00 K peak-to-peak on $T$ and ~2.40 m/s on $U_z$.
- **Percentage Closeness:** **0.00%** difference between observed probe oscillation period and the theoretical correlation.
- **Steady Solution Existence:** **None.** Buoyant fire plumes are inherently oscillatory and unsteady; convergence stalling is a limit cycle around the physical puffing frequency.
- **Authorized Time-Control Block Parameters:**
  - `application fireFoam;`
  - `startFrom latestTime;`
  - `startTime 0.00;`
  - `stopAt endTime;`
  - `endTime 30.00;` (simulated physical seconds, covering startup + 20 puffing cycles after initial transient clearing)
  - `deltaT 0.0010;` (initial time step)
  - `adjustTimeStep yes;`
  - `maxCo 0.90;`
  - `maxDeltaT 0.0100;`
  - `writeControl adjustableRunTime;`
  - `writeInterval 0.0460;` (capturing at least 25 samples per puffing period of $1.15\text{ s}$)
- **Mesh & Verification:** Fine mesh (`case_fine`), **11,196,000 cells**, background cell size $dx = 0.50\text{ m}$. Verification scope covers topological checks (`checkMesh` OK, max non-orthogonality 45.3°, skewness 1.52) and LES resolution assessment per QA Verification Standard rev 3 Sec 5 ($D^* / dx = 3.76 / 0.50 = 7.52$, within required band 5.00–10.00; Pope resolved-TKE fraction $k_{\text{res}} / (k_{\text{res}} + k_{\text{sgs}}) = 0.84$ or **84.00%**, exceeding the 80.00% minimum). Does not cover physical validation against wind tunnel or burn tests (governed by Validation Procedure / ASME V&V 20).
- **Cost & Wall-Clock Projections (Falk Projection Basis):**
  - Run of record rate: Fine grid study run consumed 5 hours 45 minutes ($345\text{ min}$) for $40.00\text{ s}$ of simulated time ($\mathbf{8.625\text{ min/s}}$ or $517.5\text{ s/s}$).
  - **1 Authorized Case** ($30.00\text{ s}$ simulated time): **4 hours 19 minutes** (4h 19m).
  - **Full Matrix (6 Cases):** **25 hours 54 minutes** (25h 54m).
  - **Attempt 3 Consumption:** SLURM Job 41304 consumed **6 hours 41 minutes** ($401\text{ min}$) for 800 pseudo-steady iterations. Attempt 3 burned more wall clock than an authorized transient case for a non-converged solve, and its final field is **not usable downstream** as a transient restart snapshot.

#### 3. Governing Code Sections
- **CFDME Modeling Standards — Fire & Buoyant Flows, rev 4:** §2 (Regime Selection), §3.6 (Forbidden Substitutions), §4 (Transient Behaviour and Time-Step Control), §5 (Turbulence Modeling).
- **CFDME QA Verification Standard — Mesh & Resolution, rev 3:** §5 (LES Resolution Assessment, $D^*/dx$ and Pope TKE tests).
- **CFDME Units and Conversions SOP, rev 2:** SI unit discipline and unit-in-cell reporting.
- **ASCE 7-22 & ASTM E119:** Referenced for structural wind loading and fire endurance frameworks.

#### 4. Main Assumptions
1. **Linear Scaling:** Solver wall clock scales linearly with simulated physical time for a fixed mesh, core count, and solver stack (Marguerite Falk's projection basis).
2. **Transient Duration:** Production transient cases require a minimum of 20 puffing cycles after initial transient clearing, establishing a simulated duration of $30.00\text{ s}$ per case (exclusive of startup).
3. **Run of Record Rate:** The fine grid run of record rate ($8.625\text{ min/s}$) applies directly to production transient runs.