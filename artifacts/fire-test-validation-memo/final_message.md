The independent engineering review of the Ocotillo WUI E119 companion simulation is complete. The simulation data was re-evaluated against the certified Red Butte test report (RBFMT-25-0918) and the CFDME Validation Procedure rev 2.

### Summary of Key Results
- **Experimental Value (D)**: 118 min (from Red Butte test report RBFMT-25-0918, governed by the single-point criterion).
- **Simulation Prediction (S)**: 131 min (from companion simulation CSV, defined as the time the unexposed surface temperature reaches the absolute temperature threshold corresponding to the 181°C rise).
- **Model Error (E)**: +13 min (S - D = 131 - 118).
- **Validation Uncertainty (u_val)**: ±9 min.
- **Acceptance Criterion (|E| ≤ 10% of D)**: 11.8 min.
- **Comparison to Criterion**: |E| = 13 min > 11.8 min (Criterion **not met**); |E| = 13 min > 9 min (Discrepancy exceeds validation uncertainty, indicating a resolved model error).
- **Largest Prediction Clearing Criterion**: 129 min (118 + 11.8).

### Governing Code Sections
- **CFDME Validation Procedure rev 2**: Sections 3 (Model-Error Formulation), 4 (Uncertainty Build-Up), and 5 (Acceptance Criterion).
- **ASTM E119-24**: Section 8 (Thermal transmission on the unexposed face).
- **ASME V&V 20-2009 (R2016)**: Standard for Verification and Validation in Computational Fluid Dynamics and Heat Transfer (Validation framework).

### Main Assumptions
- **Assembly Equivalence**: The assembly geometry (OAS-WUI-01_revC) used in the companion simulation matches the geometry documented in the certified Red Butte test report and Ironwood certification.
- **Initial Ambient**: 21°C, consistent with the certified test report.
- **Simulation Fidelity**: The companion run correctly reproduces the standard ASTM E119 furnace exposure.

### Final Disposition
The simulation **does not validate** against the E119 test as required by firm procedure. The prediction in the Section 7 stub (131 min) does not stand as a validated value, and the client-amended figure of 129 min is inadmissible due to lack of laboratory certification. The model requires rework, specifically investigating the conjugate heat transfer at the steel tie bridge, which was found to be overly sensitive in the simulation. Section 7 of the Phase 1 draft is closed with this memo, and the wildfire performance claim remains unsubstantiated. The stamp language must remain "CFD thermal analysis only. Fire-resistance rating certified separately by others."