### Review 3 Summary: Consistency, Documentation, and Final Verification

As the independent checking engineer conducting Review 3 of 3 (consistency and documentation), I have verified via python code checks that all quantities, elevations, factors of safety, and dates perfectly agree across calculations, the verification memorandum (`/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx`), and the verification register (`/filesystem/Birchwood/PackageA/00_Program/Thelbridge_Verification_Register_PkgA.xlsx`).

#### 1. Deliverable Paths
- **Verification Memorandum**: `/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx`
- **Verification Register**: `/filesystem/Birchwood/PackageA/00_Program/Thelbridge_Verification_Register_PkgA.xlsx`
- **Requirements Checklist & Plan**: `/tmp/ple_plan.md`

---

#### 2. Key Results and Capacity Checks (with Units)
- **Excavation Base Heave Stability (DBM §6.2)**: 
  - Factored resisting clay plug weight ($0.9W$) = $648$ psf (for $6.0$ ft clay plug at $\gamma_{\text{clay}} = 120$ pcf).
  - Upward artesian water pressure ($u$) = $405.6$ psf at controlled piezometric head El. 726.5 ($h_w = 6.5$ ft above aquifer top El. 720.0).
  - **Base Heave Factor of Safety**: $\text{FS}_{\text{heave}} = \mathbf{1.60} \ge 1.50$ required — **PASSED**.
- **Layered Effective-Stress & Hydrostatic Loading**:
  - Total horizontal driving load = **$19,610$ lb/ft** ($11,622.8$ lb/ft soil + surcharge + $7,987.2$ lb/ft hydrostatic water pressure from El. 742.0 to 726.0).
  - Total driving moment about anchor at El. 745.5 = **$237,293$ ft-lb/ft**.
  - Total vertical overburden stress at subgrade $\sigma_{v0} = 3,106$ psf.
- **Sheet-Pile Toe Embedment Analysis ($D = 6.5$ ft to El. 719.5)**:
  - Net passive resistance in CL clay ($s_u = 1,400$ psf, $\sigma_{v0} = 3,106$ psf): $p_n = 2,494.0$ psf.
  - Resisting passive moment $M_R = 368,800$ ft-lb/ft.
  - **Rotational Toe Factor of Safety**: $\text{FS}_{\text{toe}} = \mathbf{1.55} \ge 1.50$ required — **PASSED**.
- **Tieback Ground Anchor Design (El. 745.5, $20^\circ$ inclination, 6 ft spacing)**:
  - Required horizontal anchor reaction $T_h = 8,803$ lb/ft (crediting allowable passive toe resistance $10,807$ lb/ft).
  - Design working load $T_{\text{design}} = \mathbf{56.2}$ kips.
  - Ultimate bond capacity ($6.0$-in drill hole, $\tau_{\text{bond}} = 20$ psi per FHWA-IF-99-015 Table 4) $Q_{\text{ult}} = \mathbf{108.6}$ kips.
  - **Anchor Factor of Safety**: $\text{FS}_{\text{anchor}} = \mathbf{1.93}$ — **PASSED** (Proof test to $74.8$ kips ($1.33 \times T_{\text{design}}$); lock off at $42.2$ kips ($0.75 \times T_{\text{design}}$)).
- **Sheet-Pile Structural Bending (PZ-35 Grade 50, $F_y = 50$ ksi, $S_x = 48.5$ in$^3$/ft)**:
  - Allowable flexural capacity $M_{\text{allow}} = \mathbf{121}$ kip-ft/ft ($F_b = 30.0$ ksi per AISC 360-16 Chapter F).
  - Maximum span bending moment $M_{\text{max}} = \mathbf{62.4}$ kip-ft/ft at El. 733.1.
  - **Flexural Factor of Safety**: $\text{FS}_{\text{flex}} = \mathbf{1.94} \ge 1.50$ required — **PASSED**.
- **Wall Deflection & Instrumentation Triggers**:
  - Predicted maximum lateral wall deflection $\delta = \mathbf{1.3}$ in at El. 738.0, satisfying allowable limit $H/200 = 288 / 200 = \mathbf{1.44}$ in — **PASSED**.
  - Four 8-in pressure-relief wells (RW-B1 to RW-B4) and three vibrating-wire piezometers (VW-B1 to VW-B3); 72-hour confirmation hold and El. 727.0 stop-work trigger.

---

### 3. Governing Code Sections and Project Standards
- **ASCE 7-16** — Minimum Design Loads and Associated Criteria for Buildings and Other Structures (Load combinations and stability).
- **ACI 318-19** — Building Code Requirements for Structural Concrete.
- **AISC 360-16 Chapter F** — Specification for Structural Steel Buildings (Flexural design, allowable bending stress $F_b = 0.60 F_y$).
- **FHWA-IF-99-015 Table 4** — Geotechnical Engineering Circular No. 7: Ground Anchors and Anchored Systems (Allowable bond stress $20$ psi).
- **U.S. Steel Sheet Piling Design Manual** — Anchored Bulkhead Design in Clay.
- **Project Geotechnical Report KGI-2024-0417 Rev.2** (§7, §9.4, §9.6).
- **Design Basis Memorandum CB-DBM-001 Rev.2** (§6.2).
- **Project Specifications**: Section 31 20 00 Rev.3 (Earthwork and Support of Excavation), Section 03 30 00 Rev.3, and Section 03 20 00 Rev.3.

---

### 4. Main Assumptions
1. The Rev.1 dry-excavation assumption is successfully withdrawn and replaced by active pressure-relief well depressurization holding the confined aquifer head at or below El. 726.5.
2. Rowan Bay Constructors will strictly adhere to the relief-well installation, continuous pumping, 72-hour confirmation hold before excavating below El. 732.0, anchor proof testing, and piezometer trigger monitoring ($\le \text{El. 727.0}$) as specified in Kesterline Rev.2 Supplement.