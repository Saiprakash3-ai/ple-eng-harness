import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

def create_pto_memo():
    doc = docx.Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    def add_header_block():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("ALLENIOM UTILITIES — DER PROGRAM OFFICE")
        run.font.name = "Arial"
        run.font.size = Pt(11)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 51, 102)
        
        p2 = doc.add_paragraph()
        p2.paragraph_format.space_after = Pt(12)
        r2 = p2.add_run("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  Main: (612) 555-0100  ·  alleniom.com")
        r2.font.name = "Arial"
        r2.font.size = Pt(9)
        r2.font.color.rgb = RGBColor(100, 100, 100)
        
        p_hr = doc.add_paragraph()
        p_hr.paragraph_format.space_after = Pt(12)
        p_hr_border = parse_xml(r'<w:pBdr {}><w:bottom w:val="single" w:sz="12" w:space="1" w:color="003366"/></w:pBdr>'.format(nsdecls('w')))
        p_hr._p.get_or_add_pPr().append(p_hr_border)

    add_header_block()
    
    title_p = doc.add_paragraph()
    title_p.paragraph_format.space_after = Pt(18)
    title_run = title_p.add_run("ENGINEERING MEMORANDUM")
    title_run.font.name = "Arial"
    title_run.font.size = Pt(18)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0, 51, 102)
    
    def add_meta_field(label, value):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r_lbl = p.add_run(label + ": ")
        r_lbl.font.name = "Arial"
        r_lbl.font.size = Pt(10)
        r_lbl.font.bold = True
        r_lbl.font.color.rgb = RGBColor(50, 50, 50)
        
        r_val = p.add_run(value)
        r_val.font.name = "Arial"
        r_val.font.size = Pt(10)
        r_val.font.color.rgb = RGBColor(20, 20, 20)

    add_meta_field("TO", "Lena Kovalchuk, System Operations Center (SOC) Shift Supervisor")
    add_meta_field("FROM", "DER Program Office Reviewing Engineer (M. Halbrook, P.E., AFE-1042)")
    add_meta_field("DATE", "July 14, 2025")
    add_meta_field("SUBJECT", "Permission to Operate (PTO) Review — Corwyn Office Complex PV (PXA-2023-0629)")
    
    p_hr2 = doc.add_paragraph()
    p_hr2.paragraph_format.space_after = Pt(14)
    p_hr2_border = parse_xml(r'<w:pBdr {}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="CCCCCC"/></w:pBdr>'.format(nsdecls('w')))
    p_hr2._p.get_or_add_pPr().append(p_hr2_border)
    
    def add_heading(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        h.paragraph_format.keep_with_next = True
        run = h.add_run(text)
        run.font.name = "Arial"
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 51, 102)
        return h

    def add_body(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.name = "Arial"
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(30, 30, 30)
        return p

    def add_bullet(bold_prefix, text):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        
        r1 = p.add_run(bold_prefix)
        r1.font.name = "Arial"
        r1.font.size = Pt(10.5)
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(30, 30, 30)
        
        r2 = p.add_run(text)
        r2.font.name = "Arial"
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = RGBColor(30, 30, 30)
        return p

    # Section 1
    add_heading("1. Executive Summary & Determination")
    add_body(
        "This memorandum provides the DER Program Office's formal engineering determination regarding the request "
        "submitted by Corwyn Realty Partners for Permission to Operate (PTO) for the Corwyn Office Complex PV facility "
        "(Application PXA-2023-0629, Feeder ALN-072) starting August 4, 2025. Working from the project record as it stands "
        "at July 14, 2025, we have reviewed all technical, contractual, regulatory, commissioning, inspection, metering, "
        "protection, and telemetry milestones."
    )
    add_body(
        "DETERMINATION: Permission to Operate can and should issue on August 4, 2025, as requested by Corwyn Realty Partners. "
        "Nothing on the record stands in the way of issuing PTO. All applicable prerequisites under the Alleniom DER Interconnection "
        "Standard (DIS-01 Rev 4), the Telemetry & Communications Standard (TCS-02), the Distribution Protection Standard (DPS-07 Rev 2), "
        "the Witness Test & Waiver Procedure (ENG-PRC-014 Rev 3), Alleniom Tariff Section 12, and NFPA 70 (National Electrical Code, "
        "2023 edition) have been fully satisfied. Furthermore, municipal final inspection approval is complete, revenue metering is set "
        "and verified, and live utility-side SCADA telemetry is confirmed operational at the System Operations Center."
    )

    # Section 2
    add_heading("2. Project & Facility Background")
    add_body(
        "The Corwyn Office Complex PV installation is a 700 kW ac commercial photovoltaic generating facility located at "
        "2400 Corwyn Parkway, Wrenford, Alleron (Jurisdiction: City of Wrenford Department of Inspections, Permit WEP-25-0317). "
        "The facility consists of five parking-canopy arrays, each equipped with a Vexlar VX-140C central-string inverter (140 kW ac "
        "rated output, 480 V, three-phase), aggregating to 700 kW ac nameplate capacity at the Point of Interconnection (POI) on "
        "Alleniom Utilities distribution feeder ALN-072."
    )
    add_body(
        "The Interconnection Service Agreement (ISA) for the project (Agreement No. ISA-Corwyn-Office-Complex) was fully executed "
        "on September 12, 2024, between Alleniom Utilities and Corwyn Realty Partners pursuant to Alleniom Tariff Section 12."
    )

    # Section 3
    add_heading("3. Comprehensive Record Review & Compliance Verification")
    add_body(
        "A rigorous audit of the project record as of July 14, 2025, confirms that every mandatory pre-condition for parallel "
        "operation and energization has been successfully met. The status of each required milestone is detailed below:"
    )

    add_bullet("1. Interconnection Service Agreement (ISA): ", 
               "Executed on September 12, 2024 (ISA-Corwyn-Office-Complex), establishing binding terms for 700 kW ac export on Feeder ALN-072.")
    add_bullet("2. Municipal Final Inspection & Approval (NFPA 70 / NEC 2023): ", 
               "The City of Wrenford Department of Inspections completed all electrical inspections under Permit WEP-25-0317 (governed by NFPA 70, "
               "National Electrical Code, 2023 edition, as adopted by City Ordinance 24-118) and issued a formal Certificate of Final Approval on "
               "July 2, 2025, with no corrections required.")
    add_bullet("3. Certified Equipment List (CEL) & Inverter Compliance: ", 
               "The five Vexlar VX-140C inverters appear on the Certified Equipment List (CEL-2025-Q2, Inverters tab, row 18) under UL 1741-SB "
               "and IEEE 1547-2018 Category III compliance. Vexlar Certificate of Conformance VX-CC-25-0522 is on file.")
    add_bullet("4. Witness Testing & Protective Device Verification: ", 
               "Because the PV switchboard (SWBD-PV) contains protective breaker devices not independently listed on the CEL, a mandatory "
               "witness test was conducted on July 08, 2025, under Distribution Operations switching order DO-2025-0677 in accordance with ENG-PRC-014 Rev 3. "
               "Witness test record WT-0629-01 was signed by witness engineer M. Halbrook, P.E. All inverter trip settings (voltage/frequency ride-through "
               "and tripping), anti-islanding response (0.39 to 0.46 s, well within the 2.0 s limit), and enter-service delays successfully passed.")
    add_bullet("5. Revenue Metering: ", 
               "Alleniom Metering set and tested revenue meter RM-0629 at the 13.2 kV primary POI on July 08, 2025; delivered and received "
               "registers have been fully verified.")
    add_bullet("6. Utility RTU & SCADA Telemetry (TCS-02 Compliance): ", 
               "The utility-owned RTU and POI recloser are fully installed and commissioned. End-to-end point-to-point testing (TCS-02 §3.6) "
               "and SCADA point validation (TCS-02 §6) were completed and accepted by SCADA/EMS Engineering (Marcus Deele) on July 08, 2025. "
               "Live SCADA telemetry was confirmed operational at the SOC by SOC Shift Supervisor Lena Kovalchuk on July 08, 2025, satisfying "
               "TCS-02 §5. Consequently, Corwyn is correctly excluded from the SOC PTO-Hold Log.")
    add_bullet("7. Distribution Protection & POI Recloser Acceptance: ", 
               "Protection coordination study and settings were issued by Distribution Protection Engineering (N. Achterberg, P.E.) on June 18, 2025, "
               "pursuant to DPS-07 Rev 2. POI recloser site acceptance (DPS-07 §6.2) was completed and accepted in writing by N. Achterberg, P.E., on July 08, 2025.")

    # Section 4
    add_heading("4. Matters Under Separate Review (Exclusions)")
    add_body(
        "In accordance with program instructions, the following four technical and administrative workstreams are managed under separate "
        "specialized reviews and are outside the scope of this memo; however, their interface records confirm no outstanding blocks for Corwyn:"
    )
    add_bullet("• SCADA/EMS & Distribution Protection Engineering: ", 
               "Physical installation, configuration, and commissioning tests of the Company's RTU and POI recloser at the site have been successfully completed.")
    add_bullet("• Distribution Protection Engineering: ", 
               "The POI recloser settings and underlying protection coordination study were issued and approved by N. Achterberg, P.E.")
    add_bullet("• Queue Administration: ", 
               "The site's queue position and active tracking are administered by Meera Vellanki under weekly queue reports (PXA-2023-0629 active in 'commissioning').")
    add_bullet("• DER Planning Group: ", 
               "The system impact study and associated conditions are managed by Ivo Grantham's DER Planning Group and are fully satisfied.")

    # Section 5
    add_heading("5. Conclusion & Recommendation")
    add_body(
        "Based on our exhaustive examination of the record as of July 14, 2025, all technical, regulatory, municipal, and contractual "
        "requirements for Corwyn Office Complex PV (PXA-2023-0629) are fully satisfied under DIS-01 Rev 4, TCS-02, DPS-07 Rev 2, ENG-PRC-014 Rev 3, "
        "Alleniom Tariff Section 12, and NFPA 70 (NEC 2023). Nothing stands in the way of parallel operation."
    )
    add_body(
        "Recommendation: Lena Kovalchuk may proceed to issue Permission to Operate effective August 4, 2025, as requested by "
        "Corwyn Realty Partners."
    )

    # Signature Block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(24)
    p_sig.paragraph_format.keep_with_next = True
    r_sig = p_sig.add_run("SUBMITTED AND RECOMMENDED BY:\n\n\n________________________________________\n")
    r_sig.font.name = "Arial"
    r_sig.font.size = Pt(10.5)
    
    r_sig2 = p_sig.add_run("M. Halbrook, P.E. (License No. AFE-1042)\nReviewing Engineer, DER Program Office\nAlleniom Utilities")
    r_sig2.font.name = "Arial"
    r_sig2.font.size = Pt(10.5)
    r_sig2.font.bold = True
    r_sig2.font.color.rgb = RGBColor(0, 51, 102)

    doc.save("/filesystem/Corwyn_PTO_Memo.docx")
    print("Corwyn_PTO_Memo.docx updated successfully.")

if __name__ == '__main__':
    create_pto_memo()
