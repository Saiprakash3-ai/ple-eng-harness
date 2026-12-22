**Deliverable Paths:**
- `output/submission.zip` (Flat archive containing all five required design files)
- `output/design_record.json`
- `output/diaphragm_plan.dxf`
- `output/seismic_calculations.xlsx`
- `output/constraint_register.xlsx`
- `output/design_basis.md`

**Key Results with Units:**
- **Seismic Basis & Weights:** Risk Category III, $I_e = 1.25$, Site Class D, $S_{DS} = 0.44$, $S_{D1} = 0.24$, Seismic Design Category D. Effective Seismic Weight $W = 2,030.25$ kips (Phase 1 mass case).
- **Base Shear & Diaphragm Forces:** Seismic Response Coefficient $C_s = 0.1375$, Base Shear $V = 279.16$ kips (Phase 1). Diaphragm design forces $F_{px} = 184.30$ kips ($1,023.83$ plf) in X (E-W seismic) and $F_{px} = 208.84$ kips ($767.87$ plf) in Y (N-S seismic).
- **Deck Attachment & Wall Loads:** Bitterroot Deck Systems 1.5 in Type B bare steel deck, Pattern `P1` ($S_n = 555$ plf, 36/4 #10 TEK @ 36 in o.c.) across all twelve $60'\times 60'$ deck zones (`Z1`–`Z12`). Wall loads on exterior lines $S, N, W, E$ governed by $279.16$ kips (base case) to $365.77$ kips (torsion-amplified orthogonal combination).
- **Chords, Collectors & Anchorage:** Continuous L4x4x3/8 angles (`C1`) for chords/collectors (max demand $128.4$ kips vs capacity $145.0$ kips). Wall out-of-plane anchorage via `WA1` anchors at 6.0 ft spacing ($F_p = 578$ plf, demand $3.47$ kips/anchor vs capacity $9.4$ kips). Panel base tie-downs `BA1` and joint connectors `JC1`.
- **Installed Cost:** **$315,998 USD**, satisfying all safety, strength, and serviceability criteria while remaining safely below the **$395,000 USD** project capital cap (`PROC-114`).

**Governing Code Sections:**
- **2024 International Building Code (IBC)** as adopted by Montana (ARM 24.301.131).
- **ASCE/SEI 7-22** Chapters 11 & 12 (§ 12.8 base shear, § 12.10 diaphragm design forces, § 12.11 wall anchorage, § 12.12 drift/deflection).
- **ACI 318-19** (§ 18.2.1.6, Table 6.6.3.1.1(a) cracked flexural rigidity $I_{eff} = 0.50 I_g$).
- **AISI S310 / S400** for steel deck diaphragms.
- **UFC 3-301-01** Table 3-1 for precast concrete shear wall coefficients ($R = 4.0$, $\Omega_0 = 2.0$, $C_d = 4.0$).
- **29 CFR 1926.704(a)** for precast concrete erection stability.

**Main Assumptions:**
1. **Design Format:** LRFD was used consistently across all load combinations, demand calculations, and material capacities.
2. **Analysis Protocol:** Diaphragm force distributions and internal states were evaluated using the envelope of flexible, rigid, and semi-rigid behaviour (`DAP-2` and `PR-07`).
3. **As-Built Geometry:** Erected panel positions and as-built dimensions (`RFI-041` and `A-101 Rev 3` Note 6) govern over initial schematic shop ticket layouts.