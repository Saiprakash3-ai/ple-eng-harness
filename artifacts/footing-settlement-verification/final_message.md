**Independent Review 3 of 3: Consistency and Documentation — Completed**

All quantities, parameters, calculations, governing code sections, source inputs, assumptions, and conclusions have been verified for absolute consistency across calculations, deliverables, and summaries using code checks. All independent re-computations match perfectly, unit conversions are correct, and all documentation standards are fully met.

---

### Final Project Summary

- **Deliverable Path:** `./Thelbridge_Verification_Memo_Item051_BlockC.docx`
- **Key Results with Units:**
  - Compressible clay layer (Stratum 2, CL): thickness $H = 18\text{ ft}$ (from $\text{El. } 738.0$ to $\text{El. } 720.0$).
  - Soil parameters (Vantree Report VMT-2025-0109-CON): $C_c = 0.28$, $C_r = 0.045$, $e_0 = 0.92$, $\sigma'_0 = 1,850\text{ psf}$, $\sigma'_p = 1,900\text{ psf}$ ($\text{OCR} \approx 1.03$, normally consolidated), net stress increase $\Delta\sigma = 900\text{ psf}$.
  - Immediate settlement ($S_i$): $0.90\text{ in}$ max (Schmertmann method).
  - Primary consolidation settlement ($S_c$): $5.12\text{ in}$ (Terzaghi 1-D consolidation equation: recompression $0.06\text{ in} +$ virgin compression $5.06\text{ in}$).
  - Total estimated long-term settlement ($S_{\text{total}} = S_i + S_c$): $6.02\text{ in}$ ($\sim 6.0\text{ inches}$).
  - Project allowable settlement tolerance: $1.0\text{ inch}$ total / $0.5\text{ inch}$ differential / $1/500$ angular distortion. (Computed total settlement exceeds allowable limits by 500%).
  - Field survey monitoring (06/26/2026, Round 15): $0.61\text{ inches}$ cumulative settlement at MP-7, exhibiting an increasing rate ($0.0050\text{ in/day}$) confirming active primary consolidation.
- **Governing Code Sections:**
  - Ohio Building Code (OBC) / International Building Code (IBC 2021 edition), Chapter 18 (Soils and Foundations).
  - ASTM D2435 / D2435M (One-Dimensional Consolidation Properties of Soils).
  - AISC Design Guide 3 / Bjerrum (1963) angular distortion limits ($1/500$).
  - Project Specifications Section 31 20 00 Earth Moving (Rev.3) and Design Basis Memorandum (Rev.2).
- **Main Assumptions:**
  - Stratum 2 clay underlying Block C is continuous and homogeneous with parameters reported in Vantree Report VMT-2025-0109-CON ($Cc = 0.28$, $e_0 = 0.92$, $\sigma'_p = 1,900\text{ psf}$).
  - Structural Calculation CB-GEO-007 (Calloway Braddock) is incomplete and deficient due to its omission of primary consolidation settlement.
  - Item 051 disposition is **NOT VERIFIED** (returned to EOR for calculation revision and foundation redesign).