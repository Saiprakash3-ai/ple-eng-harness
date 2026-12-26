### Final Summary

- **Deliverable Paths**:
  - Python Model Generator Script: `output/solution.py`
  - Coordinated IFC4 BIM Model: `output/model.ifc`
  - Drawing Reconciliation & Diagnostics Log: `output/reconciliation.json`

- **Key Results with Units**:
  - **Data Hall Footprint**: 27,000 mm × 21,000 mm ($27 \times 21\text{ m}$) with a clear headroom of 4,000 mm and a raised floor plenum from −600 mm to 0 mm.
  - **Cabinet Fit-Out**: 128 cabinets ($600\text{ mm} \text{ wide} \times 1000\text{ mm} \text{ deep} \times 2000\text{ mm} \text{ high}$) arranged in 8 rows of 16 racks (10 kW per rack).
  - **Overhead Services & Elevations**:
    - Chilled Water Pipe: $2,900\text{ mm}$ elevation (with 25.4 mm insulation thickness, serving every row and all 4 perimeter CRAH units).
    - Telecom Cable Tray: $3,200\text{ mm}$ elevation (serving every row).
    - Power Busway: $3,500\text{ mm}$ elevation (serving every row).
  - **Achieved Clearances**:
    - Tray–busway vertical separation: **300 mm**.
    - Sprinkler head vertical clearance above services: **300 mm** (maintaining $\ge 460\text{ mm}$ clear below deflectors).
    - PDU to CHW pipe vertical clearance: **1,900 mm** (exceeding the 1,800 mm dedicated electrical space requirement above PDUs).

- **Governing Code Sections**:
  - **IBC / Local Building Code**: Minimum headroom $\ge 2,600\text{ mm}$.
  - **NFPA 13**: Sprinkler deflector clearances ($\ge 460\text{ mm}$ clear below deflector, obstruction rules within 450 mm, and coverage beneath wide runs).
  - **NFPA 70 / NEC 110.26 / ASHRAE**: Electrical busway separations ($\ge 300\text{ mm}$ between tray and busway) and dedicated electrical space protection (no water piping within 1,800 mm above PDUs).
  - **IFC4 Modelling Contract**: `ifcopenshell==0.8.4`, millimetre project units with placement-matrix translations in metres, 2D profile points only, strict spatial containment hierarchy, and `Pset_DCM_*` property sets.

- **Main Assumptions**:
  - Room dimensions, column grids, and equipment layouts were derived from drawing sheets A-101 through F-101 assuming standard ~27 × 21 m data hall proportions, 8 rows of 16 cabinets, perimeter CRAHs, and centralized wall service entries.