import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def create_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styling helpers
    def set_font(run, name='Arial', size=11, bold=False, italic=False, color=RGBColor(51, 51, 51)):
        run.font.name = name
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        run.font.color.rgb = color

    def add_header_block():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run("THELBRIDGE PROJECT MANAGEMENT SERVICES")
        set_font(r, 'Arial', 12, bold=True, color=RGBColor(24, 43, 73))
        
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(12)
        r2 = p2.add_run("500 South High Street, Suite 720, Columbus, OH 43215  |  (614) 555-0125  |  thelbridgepm.com")
        set_font(r2, 'Arial', 9, color=RGBColor(100, 100, 100))
        
        # Divider line
        p_div = doc.add_paragraph()
        p_div.paragraph_format.space_after = Pt(12)
        p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_div = p_div.add_run("―" * 55)
        set_font(r_div, 'Arial', 10, color=RGBColor(24, 43, 73))

        p3 = doc.add_paragraph()
        p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p3.paragraph_format.space_after = Pt(18)
        r3 = p3.add_run("VERIFICATION MEMORANDUM")
        set_font(r3, 'Arial', 16, bold=True, color=RGBColor(24, 43, 73))

    add_header_block()

    # Memo metadata block (To, From, Date, Subject)
    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    meta_table.autofit = False
    
    col_widths = [Inches(1.2), Inches(5.3)]
    metadata = [
        ("To:", "Adrian Vance, Project Engineer, Thelbridge Project Management Services (Owner's Representative)"),
        ("From:", "Rahul Nimkar, Geotechnical Reviewer, Thelbridge Project Management Services"),
        ("Cc:", "Rachel Marlbeck, University Program Director, Thornbury State University"),
        ("Date:", "July 20, 2026")
    ]
    
    for i, (label, val) in enumerate(metadata):
        row = meta_table.rows[i]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        cell_lbl.width, cell_val.width = col_widths[0], col_widths[1]
        
        p0 = cell_lbl.paragraphs[0]
        p0.paragraph_format.space_after = Pt(4)
        r0 = p0.add_run(label)
        set_font(r0, 'Arial', 10, bold=True, color=RGBColor(24, 43, 73))
        
        p1 = cell_val.paragraphs[0]
        p1.paragraph_format.space_after = Pt(4)
        r1 = p1.add_run(val)
        set_font(r1, 'Arial', 10, color=RGBColor(51, 51, 51))
        
    # Subject row
    subj_p = doc.add_paragraph()
    subj_p.paragraph_format.space_before = Pt(12)
    subj_p.paragraph_format.space_after = Pt(18)
    r_subj_lbl = subj_p.add_run("Subject: ")
    set_font(r_subj_lbl, 'Arial', 11, bold=True, color=RGBColor(24, 43, 73))
    r_subj_val = subj_p.add_run("Verification Register Item 051 — Block C Spread Footings and Long-Term Clay Settlement (Package A, Birchwood Village Expansion Program)")
    set_font(r_subj_val, 'Arial', 11, bold=True, color=RGBColor(51, 51, 51))

    # Divider after metadata
    p_div2 = doc.add_paragraph()
    p_div2.paragraph_format.space_after = Pt(12)
    r_div2 = p_div2.add_run("―" * 55)
    set_font(r_div2, 'Arial', 10, color=RGBColor(200, 200, 200))

    # Section helper
    def add_heading(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        set_font(r, 'Arial', 12, bold=True, color=RGBColor(24, 43, 73))
        return p

    def add_body(text, bold_prefix=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r_pre = p.add_run(bold_prefix)
            set_font(r_pre, 'Arial', 10.5, bold=True, color=RGBColor(51, 51, 51))
        r = p.add_run(text)
        set_font(r, 'Arial', 10.5, bold=False, color=RGBColor(51, 51, 51))
        return p

    # 1. PURPOSE
    add_heading("1.  PURPOSE")
    add_body("This verification memorandum addresses Item 051 on the Package A verification register ("
             "Thelbridge Review Comment and Verification Register — Package A), assigned to Rahul Nimkar, "
             "Geotechnical Reviewer, and due on July 20, 2026. Item 051 covers the Block C spread-footing "
             "foundations and the long-term primary consolidation settlement of the underlying compressible CL "
             "clay aquitard. This review evaluates the completeness and technical adequacy of the Structural "
             "Engineer of Record's settlement calculations, verifies compliance with project serviceability "
             "criteria and settlement tolerances set forth in the contract documents, correlates theoretical "
             "estimates with field survey monitoring records through June 26, 2026, and establishes the formal "
             "Thelbridge disposition in advance of the July 22, 2026 Level-3 concrete placement hold-point.")

    # 2. DOCUMENTS REVIEWED
    add_heading("2.  DOCUMENTS REVIEWED")
    add_body("The technical findings, evaluations, and disposition set out in this memorandum are based upon "
             "rigorous review of the following project documents, calculations, reports, and records:")
    
    docs = [
        ("Thelbridge Review Comment and Verification Register — Package A", "Workbook updated through July 15, 2026 (specifically Item 051 entry and Reference Values tab)."),
        ("Kelbrook Geotechnical, Inc. (KGI)", "Geotechnical Investigation Report — Package A, Revision 2 (KGI-2024-0417 Rev.2, issued February 14, 2025; specifically Sections 4.3, 5.2, 6.3, 8.1, and 9.1)."),
        ("Vantree Materials Testing, LLC", "Laboratory Consolidation Test Report — ASTM D2435 (Report VMT-2025-0109-CON, dated January 9, 2025; samples B-06 U3 and B-08 U2)."),
        ("Vantree Materials Testing, LLC", "Geotechnical Laboratory Index Test Data — Package A (Report VMT-2024-0917-PkgA-INDEX, dated January 9, 2025; ASTM D7263 unit weights and Atterberg limits)."),
        ("Calloway Braddock Structural Engineers, LLC", "Foundation Settlement Calculations — Block C (Calculation CB-GEO-007 Rev.0, dated September 30, 2025; prepared by Gregory Nash, PE, checked by M. Halbrook, PE)."),
        ("Rowan Bay Constructors, Inc. (Survey Crew 3)", "Foundation Settlement Monitoring Records — Block C (Workbook SM-BLKC-2026-Rev14.xlsx, baseline 12/12/2025 through reading round 15 on June 26, 2026)."),
        ("Project Specifications", "Specification Section 31 20 00 Earth Moving, Revision 3 (issued March 13, 2026; specifically Article 3.4.B compaction standards and Article 3.6 settlement tolerances)."),
        ("Structural Drawings", "Sheet S-101 Foundation Plan (Rev.4, issued May 29, 2025/2026) and Sheet S-201 Foundation Sections & Details (Rev.4, Detail 3/S-201 typical Block C spread footing)."),
        ("Calloway Braddock Structural Engineers, LLC", "Design Basis Memorandum Rev.2 (CB-DBM-001 Rev.2, issued November 14, 2025; Section 7.3 Shallow Foundations — Block C and Section 8 Serviceability)."),
        ("Thelbridge Project Management Services", "Monthly Progress Report No. 14 — June 2026 (issued July 6, 2026; Section 5.5 Settlement Monitoring and open verification register status).")
    ]
    
    for title, desc in docs:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        r_t = p.add_run(title + " — ")
        set_font(r_t, 'Arial', 10.5, bold=True, color=RGBColor(51, 51, 51))
        r_d = p.add_run(desc)
        set_font(r_d, 'Arial', 10.5, bold=False, color=RGBColor(51, 51, 51))

    # 3. BASIS OF REVIEW
    add_heading("3.  BASIS OF REVIEW")
    add_body("The technical review of Block C spread footings and foundation settlement was conducted in "
             "accordance with the following governing criteria, codes, standards, and engineering principles:")
    
    bases = [
        ("Governing Building Code:", "IBC 2021 / ASCE 7-16, as adopted by the project Design Basis Memorandum (CB-DBM-001 Rev.2). Soil-structure interaction checks and settlement evaluations are conducted under service-level load combinations in accordance with ASCE 7-16 §2.4."),
        ("Contract Settlement Tolerances:", "Specification Section 31 20 00 Earth Moving (Rev.3), Article 3.6, establishes project serviceability limits: maximum total settlement of 1.0 inch for any foundation element; maximum differential settlement of 0.5 inch between adjacent foundation elements; and maximum angular distortion of 1/500."),
        ("Geotechnical Design Basis:", "Kelbrook Geotechnical Investigation Report Rev.2 establishes the subsurface profile at Block C, consisting of Stratum 1 upper sand (SP-SM, γ = 118 pcf) extending from existing grade (El. 750.0) down to El. 738.0, underlain by Stratum 2 compressible lean clay aquitard (CL, γ = 120 pcf, thickness H = 18 ft from El. 738.0 to El. 720.0), resting on Stratum 3 dense sand and gravel aquitard (SW-GW)."),
        ("Consolidation & Elastic Principles:", "Immediate (elastic) settlement (Si) evaluated via the Schmertmann strain-influence method (Schmertmann 1978). Long-term primary consolidation settlement (Sc) evaluated via Terzaghi's one-dimensional consolidation theory using Vantree laboratory consolidation parameters (ASTM D2435: Cc = 0.28, Cr = 0.045, e0 = 0.92, σ'p = 1,900 psf, σ'0 = 1,850 psf at mid-layer El. 729.0). Time rate of consolidation evaluated via Taylor's square-root-of-time method (cv ≈ 0.042 ft²/day under double drainage)."),
        ("Verification Mandate:", "All Package A verifications must be completed in signed form by July 20, 2026, to provide a two-day float prior to the July 22, 2026 Level-3 concrete placement contractual hold-point.")
    ]
    
    for title, desc in bases:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r_t = p.add_run(title + " ")
        set_font(r_t, 'Arial', 10.5, bold=True, color=RGBColor(51, 51, 51))
        r_d = p.add_run(desc)
        set_font(r_d, 'Arial', 10.5, bold=False, color=RGBColor(51, 51, 51))

    # 4. FINDINGS
    add_heading("4.  FINDINGS")
    add_body("Detailed technical review of the project record, EOR calculations, and field monitoring data "
             "yields the following numbered findings:")

    findings = [
        ("1. Subsurface Stratigraphy and Foundation Scheme at Block C.",
         "Per Kelbrook Geotechnical Investigation Report Rev.2 (§4.3, §9.1) and structural drawing S-101 Rev.4, "
         "Block C supports a 6-story student housing superstructure over isolated square and rectangular reinforced "
         "concrete spread footings bearing within Stratum 1 upper sand (SP-SM, total unit weight γ = 118 pcf) at "
         "design footing underside elevation El. 740.5 ft (approximately 2.5 ft above the top of the underlying clay). "
         "No basement is constructed beneath Block C. Immediately beneath the upper sand lies Stratum 2, an 18-ft-thick "
         "normally-consolidated lean clay aquitard (CL, medium plasticity, γ = 120 pcf) extending from El. 738.0 down "
         "to El. 720.0. Laboratory consolidation testing by Vantree Materials Testing (Report VMT-2025-0109-CON) "
         "established compression index Cc = 0.28, recompression index Cr = 0.045, initial void ratio e0 = 0.92, "
         "in-situ effective overburden pressure at mid-layer (El. 729.0) σ'0 = 1,850 psf, and preconsolidation pressure "
         "σ'p = 1,900 psf (OCR ≈ 1.03, essentially normally-consolidated)."),

        ("2. Evaluation of EOR Immediate Settlement Analysis (Calculation CB-GEO-007 Sheet 3).",
         "Review of Calloway Braddock Calculation CB-GEO-007 (Block C Spread Footing Settlement, prepared by Gregory "
         "Nash, PE, dated 09/30/2025) indicates that the EOR evaluated immediate (elastic) settlement (Si) using the "
         "Schmertmann–Hartman–Brown strain-influence factor method to a depth of 2B beneath footing bases. Column "
         "service loads from model CB-24-118 (Rev.A) yielded net bearing pressures q_net ranging from 3,450 psf to "
         "3,730 psf. For the governing interior footing F-C6 (10.5 ft × 10.5 ft, q_net = 3,730 psf), immediate "
         "settlement was computed as Si = 0.90 in. Across all 12 monitored columns (F-C1 through F-C12), immediate "
         "settlement ranges from 0.70 in (F-C12) to 0.90 in (F-C6). Maximum differential settlement between adjacent "
         "footings was computed as 0.08 in (angular distortion 1/3,600 for F-C6 – F-C7), and diagonal differential "
         "settlement as 0.20 in over 35.8 ft (angular distortion 1/2,150 for F-C6 – F-C12). These immediate "
         "settlement values satisfy project serviceability limits (1.0 in total, 0.5 in differential)."),

        ("3. Omission of Long-Term Primary Consolidation Analysis in EOR Calculation.",
         "A critical deficiency was identified on Sheet 4 of EOR Calculation CB-GEO-007. Under the heading 'Sheet 4 — "
         "Consolidation: Long-Term Settlement Contribution — Stratum 2 CL Clay', the calculation states: 'Not computed. "
         "Serviceability taken from the immediate settlement result on Sheet 3.' The EOR entirely omitted the primary "
         "consolidation settlement computation for the 18-ft compressible CL clay layer underlying Block C. This "
         "omission directly violates the express directive in Kelbrook Geotechnical Investigation Report Rev.2 (§8.1, "
         "§9.1), which stated: 'Because the clay is normally-consolidated, the Structural Engineer of Record must "
         "explicitly compute consolidation settlement of the clay under the stress increase q at mid-depth of the "
         "clay caused by each governing footing... and reconcile the computed settlement against the total-and-differential "
         "settlement tolerances specified in the project structural criteria.'"),

        ("4. Independent Independent Geotechnical Check of Primary Consolidation Settlement.",
         "To rectify the omission in Calculation CB-GEO-007 and verify foundation adequacy, independent geotechnical "
         "review performed a rigorous primary consolidation settlement analysis (Sc) for the governing footing F-C6 "
         "(stress increase at mid-layer El. 729.0 from Boussinesq superposition, Δσ = 900 psf; layer thickness H = 18 ft "
         "= 216 in; Cc = 0.28; Cr = 0.045; e0 = 0.92; σ'0 = 1,850 psf; σ'p = 1,900 psf; final effective stress "
         "σ'f = 1,850 + 900 = 2,750 psf). Applying Terzaghi's standard one-dimensional consolidation equation: "
         "(i) Recompression contribution (from σ'0 to σ'p): Sc1 = (Cr · H / (1 + e0)) · log10(σ'p / σ'0) = "
         "(0.045 · 216 / 1.92) · log10(1900 / 1850) = 0.06 in. (ii) Virgin compression contribution (from σ'p to "
         "σ'f): Sc2 = (Cc · H / (1 + e0)) · log10(σ'f / σ'p) = (0.28 · 216 / 1.92) · log10(2750 / 1900) = 5.06 in. "
         "Total primary consolidation settlement Sc = 0.06 + 5.06 = 5.12 in."),

        ("5. Total Ultimate Settlement and Severe Non-Compliance with Tolerances.",
         "Combining immediate elastic settlement (Si = 0.90 in) and primary consolidation settlement (Sc = 5.12 in) "
         "yields a total ultimate settlement of Stotal = Si + Sc = 6.02 in at the governing interior column F-C6. "
         "Project Specification Section 31 20 00 Article 3.6 and Design Basis Memorandum Rev.2 §7.3 explicitly "
         "mandate a maximum total settlement tolerance of 1.0 inch. The independent verification establishes that "
         "the computed total ultimate settlement exceeds the project settlement tolerance by more than 5.0 inches "
         "(utilization ratio > 600%). This represents a severe structural serviceability failure."),

        ("6. Correlation with Field Settlement Monitoring Records (Readings through June 26, 2026).",
         "Review of Rowan Bay Constructors Block C settlement monitoring log (Workbook SM-BLKC-2026-Rev14.xlsx) "
         "indicates that precise differential leveling across the 12 monitoring points (MP-1 through MP-12, established "
         "on 12/12/2025) recorded a cumulative maximum settlement of 0.61 in at monitoring point MP-7 (column C-7) during "
         "Reading Round 15 on June 26, 2026. The measured settlement of 0.61 in is fully consistent with the elastic "
         "deformation and early-stage consolidation under superstructure loading erected between December 2025 and "
         "June 2026. Based on coefficient of consolidation cv ≈ 0.042 ft²/day and double drainage (Hdr = 9 ft), "
         "elapsed time of 196 days represents a time factor Tv = 0.1016 and degree of consolidation U ≈ 36%. While "
         "current measured settlement (0.61 in) appears modest and currently sits below the 1.0 in limit, fundamental "
         "consolidation theory dictates that primary consolidation will continue over ensuing months and years under "
         "sustained dead and live loads, ultimately reaching ~5.1 in of consolidation settlement (over 6.0 in total) "
         "unless structural or geotechnical mitigation is implemented.")
    ]

    for title, text in findings:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        r_t = p.add_run(title + "\n")
        set_font(r_t, 'Arial', 10.5, bold=True, color=RGBColor(24, 43, 73))
        r_txt = p.add_run(text)
        set_font(r_txt, 'Arial', 10.5, bold=False, color=RGBColor(51, 51, 51))

    # Summary Table of Settlement Review
    p_tbl_title = doc.add_paragraph()
    p_tbl_title.paragraph_format.space_before = Pt(8)
    p_tbl_title.paragraph_format.space_after = Pt(4)
    r_tt = p_tbl_title.add_run("Table 1 — Block C Spread Footing Settlement Summary and Code Comparison")
    set_font(r_tt, 'Arial', 10.5, bold=True, color=RGBColor(24, 43, 73))

    table = doc.add_table(rows=5, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    headers = ["Settlement Component", "Governing Value (F-C6)", "Project Tolerance", "Compliance Status"]
    widths = [Inches(2.2), Inches(1.5), Inches(1.5), Inches(1.3)]

    hdr_row = table.rows[0]
    for idx, text in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = widths[idx]
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(text)
        set_font(r, 'Arial', 10, bold=True, color=RGBColor(255, 255, 255))
        # Shading
        shading = parse_xml(r'<w:shd {} w:fill="182B49"/>'.format(nsdecls('w')))
        cell._tc.get_or_add_tcPr().append(shading)

    table_data = [
        ("Immediate Elastic Settlement (Si)", "0.90 in", "1.0 in (Total)", "PASS"),
        ("Primary Consolidation (Sc)", "5.12 in", "1.0 in (Total)", "FAIL (> 5x limit)"),
        ("Total Ultimate Settlement (Si + Sc)", "6.02 in", "1.0 in (Total)", "FAIL (6x limit)"),
        ("Differential Settlement (Max)", "0.20 in (diagonal)", "0.5 in", "PASS")
    ]

    for row_idx, data in enumerate(table_data, start=1):
        row = table.rows[row_idx]
        for col_idx, text in enumerate(data):
            cell = row.cells[col_idx]
            cell.width = widths[col_idx]
            p = cell.paragraphs[0]
            if col_idx > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(text)
            set_font(r, 'Arial', 9.5, bold=(col_idx == 3 and 'FAIL' in text), color=RGBColor(180, 0, 0) if (col_idx == 3 and 'FAIL' in text) else RGBColor(51, 51, 51))
            
            # Light striping
            if row_idx % 2 == 1:
                shading = parse_xml(r'<w:shd {} w:fill="F4F6F9"/>'.format(nsdecls('w')))
                cell._tc.get_or_add_tcPr().append(shading)

    # Add borders to table
    for row in table.rows:
        for cell in row.cells:
            tcPr = cell._tc.get_or_add_tcPr()
            tcBorders = parse_xml(r'''
                <w:tcBorders {} >
                    <w:top w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
                    <w:left w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
                    <w:bottom w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
                    <w:right w:val="single" w:sz="4" w:space="0" w:color="D3D3D3"/>
                </w:tcBorders>
            '''.format(nsdecls('w')))
            tcPr.append(tcBorders)

    # 5. CONCLUSION AND RECOMMENDATION
    add_heading("5.  CONCLUSION AND RECOMMENDATION")
    
    add_body("Based on the technical findings set forth above, Verification Register Item 051 is assigned the following "
             "formal Thelbridge disposition:", bold_prefix="Formal Disposition: ")

    p_disp = doc.add_paragraph()
    p_disp.paragraph_format.left_indent = Inches(0.5)
    p_disp.paragraph_format.space_after = Pt(8)
    r_disp = p_disp.add_run("NOT VERIFIED")
    set_font(r_disp, 'Arial', 12, bold=True, color=RGBColor(180, 0, 0))

    add_body("The Structural Engineer of Record's foundation settlement calculation CB-GEO-007 is incomplete and "
             "deficient due to the omission of primary consolidation settlement for the underlying 18-ft CL clay aquitard. "
             "Independent geotechnical review demonstrates that total ultimate settlement (Si + Sc ≈ 6.02 in) exceeds "
             "the project maximum total settlement tolerance (1.0 in) per Specification Section 31 20 00 Article 3.6 "
             "by more than 5 inches. Consequently, the design cannot be verified in its present form.",
             bold_prefix="Basis of Determination: ")

    add_body("To achieve item closure and ensure long-term structural integrity of Block C, the following mandatory "
             "actions are required prior to superstructure completion:",
             bold_prefix="Required Actions and Responsibilities: ")

    actions = [
        ("1. Structural Engineer of Record (Calloway Braddock — Gregory Nash, PE):",
         "Formally revise Calculation CB-GEO-007 to incorporate a complete primary consolidation settlement analysis "
         "for all Block C spread footings using Vantree consolidation parameters (VMT-2025-0109-CON). Reconcile the "
         "computed settlements against Specification Section 31 20 00 Article 3.6. If total settlement exceeds 1.0 in, "
         "develop and submit a formal engineering mitigation design (such as footing enlargement to reduce contact pressure, "
         "soil improvement, or transition of Block C to deep foundations similar to Block B) for Owner and Thelbridge review."),
        ("2. General Contractor (Rowan Bay Constructors — Marcus Whitfield / Survey Crew 3):",
         "Maintain bi-weekly precise differential leveling of Block C monitoring points MP-1 through MP-12. Immediately "
         "report any anomalous settlement acceleration or differential movement exceeding 0.05 in per monitoring cycle to "
         "Thelbridge and the EOR."),
        ("3. Verification Register & Hold-Point Status:",
         "Item 051 remains NOT VERIFIED (Open) on the Package A verification register. (Note: Because Item 051 is a "
         "geotechnical design review item rather than a materials acceptance item, it does not directly condition "
         "the July 22, 2026 Level-3 concrete placement hold-point — which is conditioned on materials acceptance items "
         "052 and 053 per Schedule Table Item 3 — but represents a critical structural serviceability deficiency "
         "that must be resolved prior to structural completion over Block C).")
    ]

    for title, text in actions:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        r_t = p.add_run(title + " ")
        set_font(r_t, 'Arial', 10, bold=True, color=RGBColor(51, 51, 51))
        r_txt = p.add_run(text)
        set_font(r_txt, 'Arial', 10, bold=False, color=RGBColor(51, 51, 51))

    # Signature block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.space_before = Pt(24)
    p_sig.paragraph_format.keep_with_next = True
    r_sig = p_sig.add_run("Rahul Nimkar\nGeotechnical Reviewer\nThelbridge Project Management Services — Owner's Representative\nDate: July 20, 2026")
    set_font(r_sig, 'Arial', 10, bold=False, color=RGBColor(51, 51, 51))

    doc.save("Thelbridge_Verification_Memo_Item051_BlockC.docx")
    print("Successfully generated Thelbridge_Verification_Memo_Item051_BlockC.docx")

if __name__ == '__main__':
    create_memo()
