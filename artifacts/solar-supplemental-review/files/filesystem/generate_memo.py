import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def create_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # Header / Letterhead
    p_org = doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_org = p_org.add_run("ALLENIOM UTILITIES — DER PROGRAM OFFICE")
    r_org.font.size = Pt(12)
    r_org.font.bold = True
    r_org.font.color.rgb = RGBColor(0x00, 0x33, 0x66)

    p_addr = doc.add_paragraph()
    p_addr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_addr = p_addr.add_run("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  alleniom.com")
    r_addr.font.size = Pt(9.5)
    r_addr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    p_addr.paragraph_format.space_after = Pt(18)

    # Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("SUPPLEMENTAL REVIEW SCREEN DETERMINATION\n(MEMO OF RECORD — REVISED & SUPERSEDING)")
    r_title.font.size = Pt(14)
    r_title.font.bold = True
    r_title.font.color.rgb = RGBColor(0x00, 0x22, 0x44)
    p_title.paragraph_format.space_after = Pt(14)

    # Metadata Table (Document Control)
    table_meta = doc.add_table(rows=2, cols=4)
    table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_headers = ['Doc no.', 'Rev', 'Date', 'Owner']
    meta_values = ['IS-BRAM-2025-07-14', 'v2', '07/14/2025', 'Interconnection Studies']
    
    for i, h in enumerate(meta_headers):
        cell = table_meta.cell(0, i)
        cell.text = h
        set_cell_background(cell, '003366')
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            
    for i, val in enumerate(meta_values):
        cell = table_meta.cell(1, i)
        cell.text = val
        set_cell_background(cell, 'F2F4F7')
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Memo Header Block (To/From/Date/Subject)
    header_data = [
        ("To:", "Meera Vellanki, Manager, Interconnection Studies"),
        ("From:", "Priya Ranganathan, Interconnection Studies"),
        ("Date:", "July 14, 2025"),
        ("Subject:", "Bramwick Commons Solar (1.8 MW, Feeder ALN-214) — Supplemental Review Screen Determination (Superseding Memo v1)")
    ]
    
    for label, val in header_data:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        r1 = p.add_run(f"{label:<10} ")
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        r2 = p.add_run(val)
        if label == "Subject:":
            r2.font.bold = True

    # Divider line
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_after = Pt(12)
    r_div = p_div.add_run("—" * 55)
    r_div.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Function to add heading
    def add_sec_heading(text):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        run = h.add_run(text)
        run.font.bold = True
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        return h

    # Section 1
    add_sec_heading("1. Project & Supersession Background")
    p = doc.add_paragraph(
        "This memorandum establishes the definitive supplemental review determination of record for the Bramwick Commons Solar "
        "application on Feeder ALN-214 as of July 14, 2025. This document formally supersedes the earlier screening memorandum "
        "issued on June 25, 2025 (Doc ID: IS-BRAM-2025-06-25, Revision v1), pursuant to SRP-3 Rev 3 §4 and §6."
    )
    p = doc.add_paragraph(
        "The earlier memorandum (v1) erroneously concluded that the application failed Screen D (100%-of-minimum-load screen for solar) "
        "by evaluating Feeder ALN-214 using sixty-minute aggregate interval data and applying an absolute overnight minimum feeder load "
        "of 1.1 MW (occurring at 03:45:00 on March 23, 2025). Pursuant to SRP-3 Rev 3 §4 (effective February 10, 2025), absolute "
        "overnight minimum loads are strictly prohibited for solar DER evaluations; instead, evaluations must be performed using "
        "fifteen-minute interval data evaluated exclusively within the daytime window (10:00–16:00 local clock time). Recomputation of "
        "the feeder AMI interval record in strict compliance with SRP-3 Rev 3 §4 supersedes the earlier analysis."
    )

    # Project Summary Table
    t_proj = doc.add_table(rows=6, cols=2)
    t_proj.alignment = WD_TABLE_ALIGNMENT.CENTER
    proj_data = [
        ("Applicant", "Bramwick Commons Solar LLC"),
        ("Project Name", "Bramwick Commons Solar"),
        ("Project ID / PXA Record", "PXA-2025-0231 (Assumed per DER Program queue alignment)"),
        ("Requested Capacity", "1.8 MW (1,800 kW) photovoltaic"),
        ("Point of Interconnection", "Feeder ALN-214 (Larkspur Ridge substation)"),
        ("Resource Type", "Solar Photovoltaic (Non-storage)")
    ]
    for idx, (k, v) in enumerate(proj_data):
        cell_k = t_proj.cell(idx, 0)
        cell_v = t_proj.cell(idx, 1)
        cell_k.text = k
        cell_v.text = v
        set_cell_background(cell_k, 'F2F4F7')
        set_cell_background(cell_v, 'FFFFFF')
        cell_k.paragraphs[0].runs[0].font.bold = True
        cell_k.paragraphs[0].runs[0].font.size = Pt(10)
        cell_v.paragraphs[0].runs[0].font.size = Pt(10)
        set_cell_margins(cell_k, top=80, bottom=80, left=120, right=120)
        set_cell_margins(cell_v, top=80, bottom=80, left=120, right=120)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # Section 2
    add_sec_heading("2. Screen Applied")
    doc.add_paragraph(
        "Screen D — 100%-of-minimum-load screen for solar, governed by Section 4 of SRP-3 (Rev 3, effective February 10, 2025). "
        "Under this mandatory screen, the requested solar DER nameplate capacity is compared against the minimum load observed on the "
        "subject feeder within the defined daytime window (10:00–16:00 local clock time), determined from authoritative feeder AMI interval data. "
        "For the application to pass this screen, the requested DER capacity must be less than or equal to the daytime-window minimum load."
    )

    # Section 3
    add_sec_heading("3. Technical Analysis & Data Source")
    doc.add_paragraph(
        "The technical review examined authoritative feeder AMI interval data extracted from the Alleniom AMI Data Warehouse for "
        "Feeder ALN-214, published in file ALN-214_AMI_Interval_Load_Export.xlsx. The parameters of the analysis are summarized below:"
    )

    t_ana = doc.add_table(rows=6, cols=2)
    t_ana.alignment = WD_TABLE_ALIGNMENT.CENTER
    ana_data = [
        ("Subject Feeder", "ALN-214 (Larkspur Ridge substation)"),
        ("Authoritative Data Source", "Alleniom AMI Data Warehouse — Feeder-aggregate interval export (ALN-214_AMI_Interval_Load_Export.xlsx)"),
        ("Data Window", "12 complete calendar months (July 1, 2024 – June 30, 2025; 35,040 total intervals evaluated)"),
        ("Interval Cadence & Alignment", "Fifteen (15) minutes, perfectly aligned to feeder AMI collection cadence"),
        ("Daytime Window Filter", "Restricted strictly to intervals with start times falling within 10:00–16:00 local clock time (per SRP-3 Rev 3 §4)"),
        ("Feeder Daytime Minimum Load Identified", "2,400 kW (2.4 MW), recorded on February 12, 2025 at 11:30:00 local time")
    ]
    for idx, (k, v) in enumerate(ana_data):
        cell_k = t_ana.cell(idx, 0)
        cell_v = t_ana.cell(idx, 1)
        cell_k.text = k
        cell_v.text = v
        set_cell_background(cell_k, 'F2F4F7')
        set_cell_background(cell_v, 'FFFFFF')
        cell_k.paragraphs[0].runs[0].font.bold = True
        cell_k.paragraphs[0].runs[0].font.size = Pt(10)
        cell_v.paragraphs[0].runs[0].font.size = Pt(10)
        set_cell_margins(cell_k, top=80, bottom=80, left=120, right=120)
        set_cell_margins(cell_v, top=80, bottom=80, left=120, right=120)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    doc.add_paragraph(
        "Note on Interval Exclusions & Compliance: No intervals within the daytime evaluation window were affected by known feeder outages, "
        "unplanned load transfers, or switching operations that would invalidate the observed minimum load of 2,400 kW. In accordance with "
        "SRP-3 Rev 3 §4, the absolute overnight minimum of 1,100 kW (observed at 03:45:00 on March 23, 2025) was excluded from consideration."
    )

    # Section 4
    add_sec_heading("4. Comparison & Determination")
    doc.add_paragraph(
        "In accordance with SRP-3 Rev 3 §4, the requested DER capacity is compared directly against the daytime-window minimum load "
        "established from the authoritative 15-minute AMI interval export:"
    )

    t_cmp = doc.add_table(rows=2, cols=3)
    t_cmp.alignment = WD_TABLE_ALIGNMENT.CENTER
    cmp_headers = ['Requested DER Capacity', 'Feeder Daytime Minimum Load', 'Screen D Determination']
    cmp_row = ['1.8 MW (1,800 kW)', '2.4 MW (2,400 kW)', 'PASSED']
    
    for i, h in enumerate(cmp_headers):
        cell = t_cmp.cell(0, i)
        cell.text = h
        set_cell_background(cell, '003366')
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = True
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            
    for i, val in enumerate(cmp_row):
        cell = t_cmp.cell(1, i)
        cell.text = val
        set_cell_background(cell, 'E6F4EA' if i == 2 else 'FFFFFF')
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.bold = (i == 2)
            r.font.size = Pt(10)
            r.font.color.rgb = RGBColor(0x13, 0x73, 0x33) if i == 2 else RGBColor(0x33, 0x33, 0x33)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    doc.add_paragraph(
        "Determination Basis: Because the requested generation capacity of 1.8 MW is less than or equal to the daytime-window minimum "
        "feeder load of 2.4 MW (1.8 MW ≤ 2.4 MW), Feeder ALN-214 has adequate minimum daytime load to absorb the solar generation "
        "without reverse power flow concerns during peak solar production hours. Screen D is formally determined to have PASSED."
    )

    # Section 5
    add_sec_heading("5. Recommendation")
    doc.add_paragraph(
        "Advance without Study Agreement. The application successfully passes Screen D of the supplemental review procedure. "
        "Because all applicable fast-track and supplemental review screening criteria are now satisfied, the application shall "
        "not be routed to a System Impact Study Agreement. Instead, the application shall proceed directly to the subsequent stages "
        "of interconnection review in accordance with the Alleniom DER Interconnection Standard (DIS-01 Rev 4)."
    )

    # Section 6
    add_sec_heading("6. Disposition & Administrative Actions")
    doc.add_paragraph("The following administrative actions are ordered upon issuance of this memorandum:")
    
    dispositions = [
        ("Queue Update:", "Return the supplemental review file to the Interconnection Studies active queue for Feeder ALN-214 with an updated 'PASSED' screening determination, removing any previously imposed failed-screen holds."),
        ("Applicant Notification:", "Notify Bramwick Commons Solar LLC of the successful supplemental review screen result and advance the project record (PXA-2025-0231) to the next phase of the fast-track interconnection process without requiring a Study Agreement."),
        ("Record Supersession:", "Formally flag the earlier screening memorandum (Studies/Bramwick_Commons_Screening_Memo_v1.docx, Doc ID: IS-BRAM-2025-06-25, dated 06/25/2025) in all DER Program files and databases as SUPERSEDED by this memorandum (Doc ID: IS-BRAM-2025-07-14, Rev v2).")
    ]
    for label, desc in dispositions:
        p = doc.add_paragraph(style='List Bullet')
        r1 = p.add_run(f"{label} ")
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        p.add_run(desc)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Signatures
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(18)
    p_sig.paragraph_format.keep_with_next = True
    p_sig.add_run("Prepared by:\n\n\n").font.size = Pt(10)
    r_sig1 = p_sig.add_run("Priya Ranganathan\n")
    r_sig1.font.bold = True
    p_sig.add_run("Staff Analyst, Interconnection Studies\nAlleniom Utilities\npriya.ranganathan@alleniom.com\n07/14/2025").font.size = Pt(10)

    p_rev = doc.add_paragraph()
    p_rev.paragraph_format.space_before = Pt(18)
    p_rev.paragraph_format.keep_with_next = True
    p_rev.add_run("Reviewed and Approved by:\n\n\n").font.size = Pt(10)
    r_sig2 = p_rev.add_run("/s/ Meera Vellanki\nMeera Vellanki\n")
    r_sig2.font.bold = True
    p_rev.add_run("Manager, Interconnection Studies\nAlleniom Utilities\n07/14/2025").font.size = Pt(10)

    # Footer / Reference Metadata
    p_foot = doc.add_paragraph()
    p_foot.paragraph_format.space_before = Pt(24)
    r_foot = p_foot.add_run(
        "File: /DER_Program/Studies/Bramwick_Commons_Screening_Memo.docx (Supersedes v1)\n"
        "Reference standards: SRP-3 Rev 3 §4 & §6 (Supplemental Review Procedure); DIS-01 Rev 4 (DER Interconnection Standard)"
    )
    r_foot.font.size = Pt(8.5)
    r_foot.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

    doc.save("Bramwick_Commons_Screening_Memo.docx")
    print("Successfully generated Bramwick_Commons_Screening_Memo.docx")

if __name__ == '__main__':
    create_memo()
