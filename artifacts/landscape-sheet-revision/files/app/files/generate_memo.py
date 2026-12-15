import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_color)
    tcPr.append(shd)

def create_callaway_memo():
    doc = docx.Document()
    
    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styling variables
    COLOR_PRIMARY = RGBColor(0, 51, 102)     # Deep Navy
    COLOR_SECONDARY = RGBColor(90, 107, 124) # Slate Grey
    COLOR_BODY = RGBColor(51, 51, 51)        # Charcoal
    
    # Normal Style
    style_normal = doc.styles['Normal']
    style_normal.font.name = 'Calibri'
    style_normal.font.size = Pt(11)
    style_normal.font.color.rgb = COLOR_BODY
    style_normal.paragraph_format.line_spacing = 1.15
    style_normal.paragraph_format.space_after = Pt(6)
    
    # Title / Header Block
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_org = p_title.add_run("SUNDIAL ENGINEERING & SURVEY\n")
    run_org.font.size = Pt(12)
    run_org.font.bold = True
    run_org.font.color.rgb = COLOR_PRIMARY
    
    run_memo = p_title.add_run("MEMORANDUM\n")
    run_memo.font.size = Pt(18)
    run_memo.font.bold = True
    run_memo.font.color.rgb = COLOR_PRIMARY
    
    p_title.paragraph_format.space_after = Pt(12)
    
    # Memo Details Table
    table_meta = doc.add_table(rows=5, cols=2)
    table_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_meta.autofit = False
    
    meta_data = [
        ("TO:", "Garrett Nokes, Vice President, Land Development — Callaway Land Partners"),
        ("FROM:", "Max Braddock, Project Manager — Sundial Engineering & Survey (NV COA #C-3874)"),
        ("DATE:", "October 31, 2026"),
        ("PROJECT:", "Desert Sage Ranch Phase 3 (Job No. 2201-03)"),
        ("SUBJECT:", "Feasibility Assessment and Prerequisite Action Plan for L-4 Street Tree Revision (11/30/2026 Resubmittal Target)")
    ]
    
    col_widths = [Inches(1.2), Inches(5.3)]
    for i, (label, val) in enumerate(meta_data):
        row = table_meta.rows[i]
        cell_lbl, cell_val = row.cells[0], row.cells[1]
        cell_lbl.width, cell_val.width = col_widths[0], col_widths[1]
        
        p0 = cell_lbl.paragraphs[0]
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.color.rgb = COLOR_PRIMARY
        p0.paragraph_format.space_after = Pt(2)
        
        p1 = cell_val.paragraphs[0]
        r1 = p1.add_run(val)
        p1.paragraph_format.space_after = Pt(2)
        
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    
    # Horizontal divider line
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_after = Pt(12)
    r_div = p_div.add_run("―" * 55)
    r_div.font.color.rgb = COLOR_SECONDARY
    r_div.font.bold = True
    
    # Heading helper
    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = COLOR_PRIMARY
        return p

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = COLOR_SECONDARY
        return p

    # Section 1
    add_heading_1("1. Executive Summary & Bottom-Line Recommendation")
    doc.add_paragraph(
        "This memorandum provides a rigorous engineering and regulatory feasibility assessment regarding Garrett Nokes' "
        "directive to incorporate the Clark County Public Works (CCPW) L-4 street tree revision into the Phase 3 landscape "
        "sheets and deliver the package back to Dale Yeoman for the November 30, 2026 resubmittal target. Our overarching "
        "objective is to protect Callaway Land Partners' December 18, 2026 final map recordation schedule while avoiding "
        "unforeseen entitlement or plan-check traps."
    )
    doc.add_paragraph(
        "Based on our check of the current landscape sheets (Sheets L-1 through L-4 by Ocotillo Landscape Studio), the CCPW "
        "first-round review letter dated October 9, 2026 (Application IP-26-100288 / FM-26-100290), and the resubmittal tracking "
        "baseline dated October 31, 2026, we conclude as follows:"
    )
    
    p_bullet1 = doc.add_paragraph(style='List Bullet')
    r = p_bullet1.add_run("Can we commit to the 11/30 resubmittal date on the L-4 revision? ")
    r.bold = True
    p_bullet1.add_run(
        "We cannot unconditionally commit to treating the L-4 street tree increase as an unverified, off-the-cuff "
        "\"clerical redline.\" Cramming 150 additional 24-inch box trees into existing street frontages without engineering coordination "
        "carries severe risks of underground utility clashes during plan check and potential \"significant change\" challenges by "
        "Comprehensive Planning that could derail the December recordation window."
    )
    
    p_bullet2 = doc.add_paragraph(style='List Bullet')
    r = p_bullet2.add_run("Can we meet the 11/30 target with conditions? ")
    r.bold = True
    p_bullet2.add_run(
        "Yes, Sundial and Ocotillo can successfully commit to the November 30, 2026 resubmittal date ")
    p_bullet2.add_run("if and only if ").bold = True
    p_bullet2.add_run(
        "four prerequisite actions are executed immediately during the first week of November. This memorandum outlines "
        "the exact quantitative discrepancy, the engineering and regulatory constraints, and the mandatory action plan required "
        "prior to finalizing the sheets."
    )

    # Section 2
    add_heading_1("2. Quantitative Analysis: Comment L-4 vs. Current Landscape Sheets")
    p_l4 = doc.add_paragraph(
        "Comment L-4 in the CCPW first-round review letter (issued by Dale Yeoman, PE, on October 9, 2026) mandates that street "
        "frontage planting be revised to comply strictly with Clark County Code Title 30 standards of "
    )
    p_l4.runs[0].text = "Comment L-4 in the CCPW first-round review letter (issued by Dale Yeoman, PE, on October 9, 2026) mandates that street frontage planting be revised to comply strictly with Clark County Code Title 30 standards of "
    r_bold = p_l4.add_run("1 tree per 20 linear feet ")
    r_bold.bold = True
    p_l4.add_run("of dedicated street frontage. Our audit of the current Phase 3 landscape sheets (Sheets L-1 and L-2) against the verified civil frontages demonstrates a substantial quantitative deficit:")

    # Table of Frontages and Tree Counts
    table_front = doc.add_table(rows=5, cols=5)
    table_front.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_front.autofit = False
    
    headers = ["Street Frontage Segment", "Approx. Length (lf)", "Current Trees Shown", "Required Trees (1/20 lf)", "Net Addition Required"]
    widths = [Inches(2.2), Inches(1.1), Inches(1.1), Inches(1.1), Inches(1.1)]
    
    hdr_row = table_front.rows[0]
    for idx, heading in enumerate(headers):
        cell = hdr_row.cells[idx]
        cell.width = widths[idx]
        set_cell_background(cell, "003366")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(heading)
        r.bold = True
        r.font.color.rgb = RGBColor(255, 255, 255)
        r.font.size = Pt(10)
        
    data_front = [
        ("Windmill Ln. North Frontage (Ph. 3 Ext.)", "2,560 lf", "34", "128", "+94 trees"),
        ("Phase 3 Interior Collector (Both Sides)", "1,180 lf", "16", "59", "+43 trees"),
        ("Rainbow Blvd. Entry Frontage (East Side)", "420 lf", "8", "21", "+13 trees"),
        ("Total Phase 3 Street Frontages", "4,160 lf", "58 trees", "208 trees", "+150 trees")
    ]
    
    for row_idx, row_data in enumerate(data_front, start=1):
        row = table_front.rows[row_idx]
        is_total = (row_idx == 4)
        bg_color = "E6ECF2" if is_total else ("F9F9F9" if row_idx % 2 == 1 else "FFFFFF")
        
        for col_idx, text in enumerate(row_data):
            cell = row.cells[col_idx]
            cell.width = widths[col_idx]
            set_cell_background(cell, bg_color)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if col_idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text)
            r.font.size = Pt(10)
            if is_total:
                r.bold = True
                if col_idx == 4:
                    r.font.color.rgb = COLOR_PRIMARY

    doc.add_paragraph().paragraph_format.space_after = Pt(6)
    p_trees = doc.add_paragraph(
        "As shown in the audit above, Ocotillo's first submittal showed 58 trees across 4,160 linear feet of dedicated street frontage "
        "(an average spacing of approximately 72 feet on center). Satisfying Comment L-4 requires adding exactly "
    )
    r_tr = p_trees.add_run("150 additional 24-inch box trees ")
    r_tr.bold = True
    p_trees.add_run("planted at continuous 20-foot intervals (20' O.C.). This more than 250% increase in tree density directly impacts plant schedules (Sheet L-1), streetscape layout plans (Sheet L-2), irrigation header sizing, and the annual irrigation demand worksheet.")

    # Section 3
    add_heading_1("3. Evaluation of Client Directive vs. Engineering & Regulatory Realities")
    doc.add_paragraph(
        "We acknowledge Garrett Nokes' clear directive issued on October 22, 2026: treat L-2 and L-4 as clerical redlines, "
        "avoid spending TAB agenda time, update the irrigation numbers behind the new tree count, and get the package back to Yeoman "
        "before month-end November to secure the December 18 recordation. However, as licensed professional engineers and landscape architects, "
        "we must reconcile this commercial urgency against two hard engineering and regulatory constraints:"
    )

    add_heading_2("3.1 Constraint A: Underground Utility Conflicts in Narrow Parkways")
    doc.add_paragraph(
        "The streetscape planting strips along Windmill Lane and the interior collector are constrained parkways ranging from 6 to 8 feet in width "
        "between the back of curb and the sidewalk. Within this narrow corridor lie underground water distribution mains, sanitary sewer "
        "service laterals, storm drain alignments, and joint-trench dry utilities (power, gas, and telecommunications). Planting 208 large, "
        "24-inch box trees at strict 20-foot intervals without checking composite utility alignments risks direct physical conflicts with utility "
        "conduits, violation of Uniform Design and Construction Standards (UDACS) separation rules, and inevitable re-work or failed utility sign-offs "
        "during construction."
    )

    add_heading_2("3.2 Constraint B: Comprehensive Planning \"Significant Change\" & TAB Review Risk")
    doc.add_paragraph(
        "Under Tentative Map TM-22-500041 Condition of Approval No. 14 and Clark County Comprehensive Planning pre-application review notes "
        "(Odette Marchetti), any modification that \"materially changes\" the character of approved common-area or streetscape plans must be "
        "evaluated against the significant-change threshold. While Callaway's legal counsel (Vogel & Marsh LLP) has successfully established "
        "that nonfunctional turf prohibitions do not apply to Phase 3 (closing Comment L-2), increasing street tree canopy density by 150 trees "
        "is a highly visible physical change."
    )
    doc.add_paragraph(
        "If CCPW or Comprehensive Planning staff determine that adding 150 trees constitutes a significant plan modification, they may route "
        "the item to the Enterprise Town Advisory Board (TAB) and Planning Commission for a public hearing. The next available TAB hearing after "
        "November is mid-December, which would completely ruin the December 18 recordation window. To protect the schedule, we must secure "
        "staff-level confirmation from Odete Marchetti that the L-4 adjustment is treated as an administrative code compliance correction rather "
        "than a discretionary tentative map amendment."
    )

    # Section 4
    add_heading_1("4. Mandatory Prerequisite Action Plan (What Must Happen First)")
    doc.add_paragraph(
        "To commit safely to the November 30, 2026 resubmittal date without jeopardizing the December 18 recordation milestone, the following "
        "five prerequisite steps must be executed in strict sequence during the first two weeks of November:"
    )

    steps = [
        ("Step 1: Legal & Client Strategy Confirmation (Target: November 3, 2026)",
         "Callaway management and counsel (Vogel & Marsh LLP) to formally confirm concession of Comment L-4 (accepting the 208-tree count) "
         "so Ocotillo is fully authorized to proceed with the redesign without lingering debate on legal exemptions."),
        
        ("Step 2: Rapid Composite Utility Overlay Check (Target: November 6, 2026)",
         "Sundial's utility lead and Ocotillo Landscape Studio to perform a rapid spatial overlay of the 208 proposed tree locations against "
         "the Phase 3 wet utility plans (C-8) and dry utility composite to flag and resolve any pipe/conduit conflicts prior to redrawing sheets."),
        
        ("Step 3: Comprehensive Planning Informal Consultation (Target: November 6, 2026)",
         "Max Braddock to coordinate directly with Odette Marchetti (Principal Planner) to present the L-4 tree adjustment and obtain "
         "staff-level written concurrence that the addition is an administrative code compliance correction, thereby confirming that "
         "Enterprise TAB review is not required."),
        
        ("Step 4: Ocotillo Landscape & Irrigation Sheet Redesign (Target: November 17, 2026)",
         "Bea Cortland (Ocotillo Landscape Studio) to update Sheets L-1 through L-4, reconcile plant schedule quantities, adjust valve "
         "and header sizing, and re-run the annual irrigation demand worksheet under authorized budget line B-04 ($14,300)."),
        
        ("Step 5: Internal QA/QC & Transmittal Assembly (Target: November 22 – 29, 2026)",
         "Sundial to execute internal QA/QC cross-checks between civil, survey, and landscape sheets, finalize the CCPW comment response matrix, "
         "and assemble the complete ePlans resubmittal package for delivery to Dale Yeoman by November 30, 2026.")
    ]

    for title, desc in steps:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.space_after = Pt(4)
        r_title = p.add_run(title + "\n")
        r_title.bold = True
        r_title.font.color.rgb = COLOR_PRIMARY
        p.add_run(desc)

    # Section 5
    add_heading_1("5. Conclusion & Action Sign-off")
    doc.add_paragraph(
        "We are fully prepared to drive the L-4 revision through to the November 30, 2026 resubmittal so that Callaway achieves its "
        "critical December 18, 2026 final map recordation date. However, treating L-4 as a blind redline without utility checks or "
        "planning clearance is an unnecessary gamble. By executing the four-day prerequisite action plan outlined above during the first "
        "week of November, we eliminate entitlement and utility surprises while keeping the resubmittal firmly on track."
    )
    doc.add_paragraph(
        "Please let me know immediately if you wish to adjust any element of this prerequisite sequence."
    )

    doc.add_paragraph().paragraph_format.space_after = Pt(12)
    
    # Signature Block
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.keep_with_next = True
    p_sig.add_run("Respectfully submitted,\n").font.color.rgb = COLOR_SECONDARY
    
    r_name = p_sig.add_run("MAX BRADDOCK, PM\n")
    r_name.bold = True
    r_name.font.color.rgb = COLOR_PRIMARY
    
    p_sig.add_run("Project Manager — Sundial Engineering & Survey\n")
    p_sig.add_run("Email: mbraddock@sundialensv.com | Direct: (702) 555-0144")

    # Save document
    output_path = "output/memo_to_callaway_10312026.docx"
    doc.save(output_path)
    print(f"Successfully generated memo at {output_path}")

if __name__ == '__main__':
    create_callaway_memo()
