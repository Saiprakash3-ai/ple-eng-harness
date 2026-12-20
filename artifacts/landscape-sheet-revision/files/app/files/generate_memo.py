import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

def create_memo():
    os.makedirs("output", exist_ok=True)
    doc = Document()
    
    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Styling / Color Palette (Professional Navy & Slate)
    NAVY = RGBColor(0, 51, 102)
    CHARCOAL = RGBColor(51, 51, 51)
    GREY = RGBColor(119, 119, 119)
    
    # Helper for adding headings with styling
    def add_title(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(18)
        run.font.bold = True
        run.font.color.rgb = NAVY
        p.paragraph_format.space_after = Pt(4)
        return p

    def add_subtitle(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(12)
        run.font.bold = True
        run.font.color.rgb = GREY
        p.paragraph_format.space_after = Pt(18)
        return p

    def add_h1(text):
        p = doc.add_paragraph()
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = NAVY
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        return p

    def add_body(text, bold_prefix=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r_bold = p.add_run(bold_prefix)
            r_bold.font.name = 'Calibri'
            r_bold.font.size = Pt(11)
            r_bold.font.bold = True
            r_bold.font.color.rgb = CHARCOAL
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.font.color.rgb = CHARCOAL
        return p

    def add_bullet(text, bold_prefix=None):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r_bold = p.add_run(bold_prefix)
            r_bold.font.name = 'Calibri'
            r_bold.font.size = Pt(11)
            r_bold.font.bold = True
            r_bold.font.color.rgb = CHARCOAL
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.font.color.rgb = CHARCOAL
        return p

    # MEMORANDUM HEADER BLOCK
    add_title("MEMORANDUM")
    add_subtitle("SUNDIAL ENGINEERING & SURVEY — CIVIL ENGINEERING & LAND SURVEYING")
    
    # Memo metadata table
    table = doc.add_table(rows=5, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    meta_data = [
        ("TO:", "Garrett Nokes, Vice President, Land Development — Callaway Land Partners, LLC"),
        ("FROM:", "Max Braddock, PE, Project Manager — Sundial Engineering & Survey"),
        ("DATE:", "October 31, 2026"),
        ("PROJECT:", "Desert Sage Ranch — Phase 3 (Job No. 2201-03)"),
        ("SUBJECT:", "Feasibility of L-4 Street Tree Revision and November 30, 2026 Resubmittal Commitment")
    ]
    
    for i, (k, v) in enumerate(meta_data):
        row = table.rows[i]
        cell_k = row.cells[0]
        cell_v = row.cells[1]
        
        cell_k.width = Inches(1.2)
        cell_v.width = Inches(5.3)
        
        pk = cell_k.paragraphs[0]
        pk.paragraph_format.space_after = Pt(2)
        rk = pk.add_run(k)
        rk.font.name = 'Calibri'
        rk.font.size = Pt(11)
        rk.font.bold = True
        rk.font.color.rgb = NAVY
        
        pv = cell_v.paragraphs[0]
        pv.paragraph_format.space_after = Pt(2)
        rv = pv.add_run(v)
        rv.font.name = 'Calibri'
        rv.font.size = Pt(11)
        rv.font.color.rgb = CHARCOAL

    # Horizontal divider line
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(6)
    p_div.paragraph_format.space_after = Pt(12)
    r_div = p_div.add_run("―" * 55)
    r_div.font.color.rgb = NAVY
    r_div.font.bold = True

    # 1. EXECUTIVE SUMMARY
    add_h1("1. Executive Summary & Recommendation")
    add_body("This memorandum evaluates whether Sundial Engineering & Survey and Ocotillo Landscape Studio can commit to incorporating the L-4 street tree revision into the landscape sheets and returning the complete resubmittal package to Clark County Public Works (Dale Yeoman, PE) by the target date of November 30, 2026.")
    add_body("Based on our check against the current landscape sheets (L-1 through L-4, dated August 21, 2026), the first-round review comment letter from Clark County Public Works dated October 9, 2026 (Application Nos. IP-26-100288 / FM-26-100290), and the Phase 3 Resubmittal Tracker (DSR_Ph3_Resubmittal_Tracker.xlsx), ", "Recommendation: ")
    add_body("We can commit to the November 30, 2026 resubmittal target, ", "Yes — ")
    add_body("conditionally. The schedule remains viable to protect the December 18, 2026 final map recordation date, provided that Ocotillo Landscape Studio delivers the revised landscape sheets and updated annual irrigation demand worksheet by mid-November, and that Callaway Land Partners promptly clears the client-side prerequisites outlined in this memorandum.")
    add_body("Garrett's directive to treat the landscape revision as a clerical redline and avoid introducing discretionary design scope that would trigger Enterprise TAB review is fully achievable. Comment L-4 is a mandatory staff compliance correction under Clark County Code Title 30 ch. 30.64 (addressing street frontage tree count), not a discretionary design change.")

    # 2. CHECK AGAINST CURRENT LANDSCAPE SHEETS & RESUBMITTAL TRACKER
    add_h1("2. Check Against Current Landscape Sheets & Resubmittal Tracker")
    add_body("A rigorous technical audit of the current Phase 3 landscape sheets (L-1 through L-4) and the resubmittal tracker reveals the following baseline conditions and specific discrepancies addressed by the County's review letter:")
    
    add_bullet(" — Sheets L-1 through L-4 were prepared by Ocotillo Landscape Studio (Bea Cortland, PLA #742) and submitted on August 21, 2026, under application numbers IP-26-100288 (Improvement Plans) and FM-26-100290 (Final Map).", "Current Landscape Sheets (08/21/2026 Submittal):")
    add_bullet(" — Clark County Public Works first-round review letter dated October 9, 2026 contains 30 General Comments across grading/drainage (G-1 to G-8), landscape (L-1 to L-6), fire access (F-1 to F-4), utilities (U-1 to U-5), and mapping (M-1 to M-7), plus 6 Advisory Comments.", "Resubmittal Tracker & Comment Letter:")
    add_bullet(" — Comment L-4 cites Clark County Code Title 30 ch. 30.64, which mandates one (1) tree per twenty (20) linear feet of dedicated street frontage. The County calculates 4,160 linear feet of applicable street frontage across Phase 3 (Windmill Ln. south frontage: 2,560 lf; Interior Collector both sides: 1,180 lf; Rainbow Blvd. entry frontage: 420 lf). Based on this frontage, 208 street trees are required; however, the submitted L-2 and L-1 sheets showed only 58 street trees, resulting in a deficit of 150 trees.", "The Core Issue (Comment L-4):")
    add_bullet(" — Comment L-2 required turf classification analysis for Parcel A (Parcel D on civil sheets). This item is resolved by legal counsel (Vogel & Marsh memo dated Oct 20, 2026), confirming that because Phase 3 is zoned R-2 detached and mapped as single-family residential, the nonfunctional turf prohibition under AB 356 does not apply, and the 18,400 sf of turf in the common-area park is exempt.", "Related Landscape Comments (L-1 to L-6):")

    # 3. SCHEDULE FEASIBILITY & CRITICAL PATH ANALYSIS
    add_h1("3. Schedule Feasibility & Critical Path Analysis")
    add_body("To determine whether the November 30, 2026 resubmittal date is achievable, we have evaluated the critical path leading to counter delivery at Public Works:")
    
    add_bullet(" — The resubmittal package must be logged back in at Clark County Public Works on or before Monday, November 30, 2026. Internal Sundial target for completion of all revised sheets, comment responses, and red-lines is Friday, November 22, 2026. This allows one full week (Nov 23–30) for engineering QA/QC, principal review, signature routing, and transmittal assembly.", "Target Resubmittal Date:")
    add_bullet(" — Meeting the November 30 resubmittal date preserves the target final map recordation date of December 18, 2026. Per Title Officer Neil Petrosyan (Silver Butte Title & Escrow) and tentative map records (TM-22-500041), the tentative map entitlement runway extends to March 14, 2028 (incorporating the 2-year statutory extension under NRS 278.360), meaning the entitlement itself is secure; however, expediting the Phase 3 final map recordation before year-end is critical for Callaway's construction and financing schedule.", "Entitlement & Recordation Runway:")
    add_bullet(" — Ocotillo Landscape Studio requires approximately two weeks to adjust plant layouts, add 150 24-box trees along the street strips without creating utility conflicts, update the plant schedule on Sheet L-1, and revise the annual irrigation demand worksheet. Delivery of revised L-sheets to Sundial is scheduled for November 13–14, 2026.", "Landscape Turnaround Window:")

    # 4. WHAT MUST HAPPEN FIRST
    add_h1("4. What Must Happen First (Action Items & Prerequisites)")
    add_body("To maintain the 11/30 resubmittal schedule without disruption, the following actions must occur immediately in order of priority:")
    
    add_bullet(" — Callaway Land Partners must confirm the final park amenity program for Parcel A (Parcel D on civil plans) and provide the authorized signatory for the Owner's Certificate and Dedication block (Comment M-5 / Outstanding Item #3 & #7).", "1. Client-Side Confirmations (Callaway):")
    add_bullet(" — Ocotillo Landscape Studio (Bea Cortland, PLA) must complete the revision of sheets L-1 through L-4, incorporating 150 additional street trees (bringing the street frontage total to 208 trees), ensuring proper spacing, curb setbacks (no turf within 10 ft of curb per 30.64.030(j)), and affixing signed and sealed stamps (Comment L-1).", "2. Landscape Sheet Revisions (Ocotillo):")
    add_bullet(" — Ocotillo must update the annual irrigation demand worksheet (`DSR_Irrigation_Demand_Worksheet.xlsx`) to reflect the increased tree count and hydrozone adjustments.", "3. Irrigation Demand Worksheet Update (Ocotillo):")
    add_bullet(" — Sundial utilities and grading leads must perform a back-check of the revised L-sheets against the improvement plans (C-1 through C-9) and dry utility composite to ensure no spatial or vertical conflicts exist between the 208 street trees and underground utilities.", "4. Civil & Utility Back-Check (Sundial):")
    add_bullet(" — Sundial PM Max Braddock must finalize responses to all 30 comments in the resubmittal response matrix, incorporating Adrienne Vogel's turf exemption memo for Comment L-2, drainage reconciliation memos for G-1 through G-8, and updated will-serve letters for U-2.", "5. Comment Response Matrix Finalization (Sundial):")
    add_bullet(" — Complete formal QA/QC review across all disciplines by November 22, 2026, and assemble the complete transmittal package for counter delivery to Dale Yeoman by November 30, 2026.", "6. QA/QC and Transmittal Assembly:")

    # 5. GOVERNING CODES, STANDARDS & CONSTRAINTS
    add_h1("5. Governing Codes, Standards & Hard Constraints")
    add_body("The resubmittal is governed by the following regulatory standards and project constraints:")
    
    add_bullet(" — Clark County Code Title 30 ch. 30.64 (Landscaping and Screening Standards, specifically street frontage tree spacing of 1 tree per 20 lf, and section 30.64.030(j) prohibiting turf within 10 ft of curb).", "Local Regulations:")
    add_bullet(" — NRS 278.360 (Tentative map presentation and recordation timeline).", "Statutory Provisions:")
    add_bullet(" — Adherence to the approved master drainage study (RFCD criteria), UDACS utility separation standards (10-ft horizontal / 18-in vertical water/sewer), and Construction Site BMP Manual (NDEP NVR100000 ESC requirements).", "Engineering Standards:")
    add_bullet(" — Strict adherence to Garrett Nokes' instruction: treat landscape revisions as clerical corrections to meet County staff requirements; do not introduce discretionary changes that would alter approved plan character or trigger Enterprise TAB review under Condition 14 of TM-22-500041.", "Hard Constraint / Objective:")

    # 6. SIGNATURE BLOCK
    add_h1("6. Conclusion & Authorization")
    add_body("We are fully prepared to execute the L-4 street tree revision and complete the resubmittal package for Clark County Public Works by November 30, 2026. Please confirm your concurrence so that Ocotillo and Sundial can proceed immediately with the final sheet revisions.")
    
    p_sig_space = doc.add_paragraph()
    p_sig_space.paragraph_format.space_before = Pt(24)
    
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.keep_with_next = True
    p_sig.paragraph_format.space_after = Pt(2)
    r_sig_label = p_sig.add_run("SUBMITTED AND APPROVED BY:")
    r_sig_label.font.name = 'Calibri'
    r_sig_label.font.size = Pt(11)
    r_sig_label.font.bold = True
    r_sig_label.font.color.rgb = NAVY
    
    p_name = doc.add_paragraph()
    p_name.paragraph_format.space_after = Pt(2)
    r_name = p_name.add_run("Max Braddock, PE\nProject Manager / Senior Professional Engineer\nSundial Engineering & Survey")
    r_name.font.name = 'Calibri'
    r_name.font.size = Pt(11)
    r_name.font.bold = True
    r_name.font.color.rgb = CHARCOAL

    p_sigline = doc.add_paragraph()
    p_sigline.paragraph_format.space_before = Pt(18)
    p_sigline.paragraph_format.space_after = Pt(2)
    r_sline = p_sigline.add_run("_________________________________________         __________________")
    r_sline.font.name = 'Calibri'
    r_sline.font.size = Pt(11)
    r_sline.font.bold = True
    r_sline.font.color.rgb = GREY
    
    p_sigtxt = doc.add_paragraph()
    p_sigtxt.paragraph_format.space_after = Pt(0)
    r_stxt = p_sigtxt.add_run("Signature                                                           Date (10/31/2026)")
    r_stxt.font.name = 'Calibri'
    r_stxt.font.size = Pt(10)
    r_stxt.font.color.rgb = GREY

    doc.save("output/Callaway_Memo_L4_Street_Tree_Resubmittal_10312026.docx")
    print("Successfully created output/Callaway_Memo_L4_Street_Tree_Resubmittal_10312026.docx")

if __name__ == '__main__':
    create_memo()
