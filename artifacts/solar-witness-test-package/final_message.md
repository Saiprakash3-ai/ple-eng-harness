### Independent Checking Engineer Review 3 of 3: Consistency & Documentation — Final Summary

#### 1. Deliverable Paths
* **Main Deliverable**: `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (Microsoft Word Document format (.docx), filed in the Program Office's municipal commissioning folder in the document store).
* **Plan / Requirements Checklist**: `/tmp/ple_plan.md` (Markdown format).

#### 2. Key Results (with Units)
* **Batch Scope & Reconciliation (As of 07/14/2025)**: 
  * Total municipal arrays originally submitted: **6 arrays**.
  * Arrays with active status: **5 arrays** (Cravenwood High [860 kW], Darnwick Elementary [640 kW], Holcott Library [510 kW], Lockmere Middle [720 kW], Marden Falls WRF [980 kW]).
  * Withdrawn array: **1 array** (Tresbay Community Center [560 kW], withdrawn on 07/09/2025 per OpenProject WP-45, excluded from active batch processing).
* **CEL Carriage Audit & Waiver Eligibility Determination**:
  * *Cravenwood High School Array* (860 kW, Solmery Power SM-215K-3P [4 × 215 kW]): Carried on CEL-2025-Q2 -> **Waiver Eligible**.
  * *Lockmere Middle School Array* (720 kW, Torvane Electric TE-180K [4 × 180 kW]): Carried on CEL-2025-Q2 -> **Waiver Eligible**.
  * *Marden Falls Water Reclamation Facility Array* (980 kW, Solmery Power SM-245K-3P [4 × 245 kW]): Carried on CEL-2025-Q2 -> **Waiver Eligible**.
  * *Darnwick Elementary School Array* (640 kW, Arvexa PV-750): Not carried on CEL-2025-Q2 nor CEL-2024-Q4 -> **Witness Test Required**.
  * *Holcott Public Library Array* (510 kW, Selvix SV-720): Listed in superseded CEL-2024-Q4 but delisted in CEL-2025-Q2 -> **Witness Test Required** per ENG-PRC-014 §3.
* **System Operations Center (SOC) Release Assessment (As of 07/14/2025)**:
  * **Releaseable by SOC (2 Arrays)**: *Lockmere Middle* (720 kW, RTU asset RTU-LKM-171-04 installed, SCADA points verified with SOC on 06/17/2025 per ticket TKT-25-04188, continuous live telemetry active) and *Marden Falls WRF* (980 kW, RTU installed, SCADA verified end-to-end) have completed construction, waiver-eligible inverters on the current CEL, and active live telemetry. SOC can be asked to release them upon formal Standards Engineering waiver countersignature.
  * **Withheld from SOC Release (3 Arrays)**: *Cravenwood High* (860 kW), *Darnwick Elementary* (640 kW), and *Holcott Library* (510 kW) have pending utility RTU/telemetry installations and/or require witness tests -> **SOC Release Withheld** per TCS-02 §5.
* **Witness-Test Package (Darnwick Elementary & Holcott Library)**:
  * **Test Scope**: IEEE 1547.1 protective-function trip tests (over/under voltage [27/59], over/under frequency [81U/81O]), anti-islanding functional trip test, Category II voltage and frequency ride-through verifications, and protective relay coordination/interlock checks.
  * **Roles**: Customer or qualified commissioning agent performs tests and supplies calibrated instrumentation and qualified operators; Alleniom Utilities Witness Engineer observes execution, records data, verifies pass/fail criteria, and issues formal test disposition.
  * **Prerequisites**: Completed commissioning checklist (Sections 1–4 signed off), approved settings sheet and coordination study, manufacturer certificate of conformance, and construction complete sign-off.

#### 3. Governing Code Sections & Standards
* **ENG-PRC-014 Rev 3 (DER Witness Test & Waiver Procedure, effective 04/30/2025)**: §3 (Waiver Eligibility Rule restricting waivers strictly to current CEL edition) and §4 (Procedure for CEL lookups, witness testing, and documentation).
* **CEL-2025-Q2 (Certified Equipment List, published 04/30/2025)**: Body inverters tab and supersession rules superseding CEL-2024-Q4.
* **DIS-01 Rev 4 (Alleniom DER Interconnection Standard, effective 03/01/2024)**: §6 (Commissioning and testing requirements based on IEEE 1547-2018 / 1547.1).
* **TCS-02 Rev 1 (Telemetry & Communications Standard, effective 06/01/2021)**: §3 (RTU requirements) and §5 (Telemetry Condition for Permission to Operate — absolute prohibition of PTO without live telemetry for DER ≥500 kW).
* **DPS-07 Rev 2 (Distribution Protection Standard)**: §4.2 (Protective device requirements).

#### 4. Main Assumptions
1. **Withdrawal Finality**: The withdrawal of the Tresbay Community Center array on July 9, 2025 (OpenProject WP-45) is final for this batch review cycle, leaving five active municipal arrays in scope.
2. **CEL Edition Control**: CEL-2025-Q2 (published April 30, 2025) is the sole controlling equipment list; superseded editions (CEL-2024-Q4) confer no waiver eligibility per ENG-PRC-014 §3, and delisting at republication is treated as a substantive event.
3. **Telemetry Prerequisite**: Live telemetry verification to the SOC per TCS-02 §5 is an absolute prerequisite for PTO issuance, independent of witness test waiver eligibility.