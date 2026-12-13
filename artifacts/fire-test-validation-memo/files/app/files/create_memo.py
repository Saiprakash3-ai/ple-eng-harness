import docx

doc = docx.Document()
doc.add_heading('MEMORANDUM', 0)

doc.add_paragraph('To: Bianca Rennert, Ocotillo Additive Structures')
doc.add_paragraph('From: Gordon Selby, PE, The CFD Mechanical Engineer, LLC')
doc.add_paragraph('Date: 10/10/2025')
doc.add_paragraph('Subject: Validation of E119 Companion Simulation for Phase 1 Draft')

doc.add_paragraph('This memo provides the validation of the E119 companion simulation for the Ocotillo Phase 1 draft, pursuant to the firm\'s CFDME Validation Procedure rev 2.')

doc.add_heading('1. Assembly Verification', level=1)
doc.add_paragraph('The assembly in the companion run (OAS-WUI-01_revC) matches the assembly certified by Ironwood (IWFPE-CERT-25-0374) based on the Red Butte test report (RBFMT-25-0918). Both describe a 305 mm double-wythe printed-concrete assembly with a 205 mm open-air cavity, connected by 9-gauge truss-type steel ties at 600 mm vertical spacing.')

doc.add_heading('2. Governing Criterion and Validation Rollup', level=1)
doc.add_paragraph('The governing criterion is the single-point unexposed-face temperature rise of 181 degC above initial ambient (absolute unexposed surface temperature = 181 + 21 = 202 degC). The validation rollup is presented below:')
table = doc.add_table(rows=2, cols=4)
table.style = 'Table Grid'
table.cell(0, 0).text = 'S (min)'
table.cell(0, 1).text = 'D (min)'
table.cell(0, 2).text = 'E (min)'
table.cell(0, 3).text = 'u_val (min)'
table.cell(1, 0).text = '131'
table.cell(1, 1).text = '118'
table.cell(1, 2).text = '+13'
table.cell(1, 3).text = '±9'
doc.add_paragraph('Sources: S from companion run E119_companion_sim_results.csv; D from Red Butte test report RBFMT-25-0918 §5.3.')

doc.add_paragraph('The primary acceptance criterion is |E| <= 10% of D = 11.8 min. |E| = 13 min > 11.8 min, and |E| > u_val = 9 min. The simulation results fall outside the firm\'s acceptable validation band.')
doc.add_paragraph('The largest prediction that would have cleared the criterion is 129 min.')

doc.add_heading('3. Disposition on Bianca\'s Figure', level=1)
doc.add_paragraph('The amendment to D = 129 min proposed in the correspondence of 10/09/2025 cannot be adopted. Per CFDME Validation Procedure Section 6, the laboratory of record must issue a re-certified report. Client-amended figures, including thermocouple-calibration corrections not verified by the laboratory, are inadmissible.')

doc.add_heading('4. Model Assessment and Rework', level=1)
doc.add_paragraph('The model consistently over-predicts endurance. The time separation between the two criteria (Test: 45 min, Run: 46 min) is well-reproduced, suggesting good relative fidelity, but the absolute timing is in error. The governing point sits 85 degC (Test) vs 91.2 degC (Run) above the nine-point mean, indicating the local thermal bridge at the tie is overly sensitive in the simulation.')
doc.add_paragraph('Rework is required to investigate the conjugate heat transfer at the tie. No rework has been initiated.')

doc.add_heading('5. Phase 1 Impact and Wildfire Claim', level=1)
doc.add_paragraph('This validation exercise establishes fidelity against E119, not wildfire exposure. A wildfire performance claim remains unsubstantiated. Future comparisons must be reported in the form E = S - D, with all associated uncertainty.')
doc.add_paragraph('The certified 1-hour rating remains unchanged; only Ironwood can act on revisions. The stamp language "CFD thermal analysis only. Fire-resistance rating certified separately by others" is mandatory.')

doc.add_heading('6. Checklist Disposition', level=1)
doc.add_paragraph('Section 7 of the Phase 1 draft is hereby closed with the inclusion of this memo. All other items in the review checklist remain open.')

doc.save('output/Ocotillo_Validation_Memo.docx')
