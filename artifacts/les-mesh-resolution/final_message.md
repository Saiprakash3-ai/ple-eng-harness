**Deliverable Path:**
- `/filesystem/CFDME-2025-041_resolution_note_revA.docx`

**Key Results with Units:**
- **Plume Resolution Index ($D^*/dx$):** $7.5$ ($7.52$, dimensionless), fully satisfying the firm acceptance band of $5.0$ to $10.0$ per *CFDME QA Verification Standard rev 3 §5.1*.
- **Fine Grid Cell Size ($dx$):** $0.5\text{ m}$ (background cell edge length in the buoyancy-dominated region).
- **Plume Characteristic Diameter ($D^*$):** $3.76\text{ m}$ (computed from design fire heat release rate $\dot{Q} = 30.1\text{ MW}$ / $30,100\text{ kW}$).
- **Pope Resolved-TKE Fraction:** $84\%$ ($k_{\text{res}} / [k_{\text{res}} + k_{\text{sgs}}] = 0.84$), exceeding the firm's $\ge 80\%$ minimum threshold per *QA Verification Standard rev 3 §5.2*.
- **Item Closure Status:** Item 4 on the Ocotillo peer-review checklist can close immediately upon updating Report Section 6 (Verification) with the required five-item verification metrics.

**Governing Code & Standard Sections:**
- *CFDME QA Verification Standard — Mesh & Resolution rev 3* (§2 definitions, §3 general requirements, §5 LES resolution acceptance, §6 reporting requirements).
- *CFD Modeling Standards — Fire & Buoyant Flows rev 4* (§2 Froude regime classification, §3 fire solver stack, §4 transient behavior).
- *CFDME Units and Conversions SOP rev 2* (§1 SI internal discipline and unit-bearing reporting).
- *CFDME Validation QA Procedure & Acceptance Criterion rev 2* (§3 model-error formulation, §4 uncertainty build-up, §5 acceptance criterion).

**Main Assumptions:**
- Standard reference atmosphere conditions ($\rho_\infty = 1.204\text{ kg/m}^3$, $T_\infty = 293.15\text{ K}$) establish the normative non-dimensionalisation scale $D^* = 3.76\text{ m}$. This scaling is physically robust because the ideal gas law ensures $\rho_\infty T_\infty = p_0 / R$ is invariant, meaning site summer temperatures ($35\text{--}42^\circ\text{C}$) do not alter $D^*$.
- Existing three-grid verification study results from the file server are complete and fully representative of the fine-mesh build (OAS-WUI-01_revC), requiring no new runs.