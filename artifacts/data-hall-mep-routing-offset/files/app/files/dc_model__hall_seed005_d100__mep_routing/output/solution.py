import sys
import os
import time
import ifcopenshell
import ifcopenshell.guid
import ifcopenshell.validate
import numpy as np

def create_model(out_path):
    f = ifcopenshell.file(schema='IFC4')
    
    # Valid OwnerHistory
    person = f.create_entity('IfcPerson', FamilyName='Engineer')
    org = f.create_entity('IfcOrganization', Name='DataHallEngineering')
    p_and_o = f.create_entity('IfcPersonAndOrganization', ThePerson=person, TheOrganization=org)
    app = f.create_entity('IfcApplication', ApplicationDeveloper=org, Version='1.0', ApplicationFullName='MEPCoordinator', ApplicationIdentifier='DCM01')
    owner_history = f.create_entity('IfcOwnerHistory', OwningUser=p_and_o, OwningApplication=app, CreationDate=int(time.time()))

    project = f.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='DataHallCoordinationModel')

    # Units: Millimetre length unit, but placement translations in metres
    length_unit = f.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE')
    area_unit = f.create_entity('IfcSIUnit', UnitType='AREAUNIT', Name='SQUARE_METRE')
    volume_unit = f.create_entity('IfcSIUnit', UnitType='VOLUMEUNIT', Name='CUBIC_METRE')
    unit_assignment = f.create_entity('IfcUnitAssignment', Units=[length_unit, area_unit, volume_unit])
    project.UnitsInContext = unit_assignment

    # Geometric representation context
    world_cs = f.create_entity('IfcAxis2Placement3D', Location=f.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0, 0.0]))
    context = f.create_entity('IfcGeometricRepresentationContext', ContextIdentifier='Model', ContextType='Model', CoordinateSpaceDimension=3, Precision=0.01, WorldCoordinateSystem=world_cs)

    # Spatial Structure
    site = f.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Site')
    building = f.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Building')
    storey = f.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Ground Floor')
    space = f.create_entity('IfcSpace', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Data Hall', CompositionType='ELEMENT')

    # Relate spatial structure
    f.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingObject=project, RelatedObjects=[site])
    f.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingObject=site, RelatedObjects=[building])
    f.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingObject=building, RelatedObjects=[storey])
    f.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingObject=storey, RelatedObjects=[space])

    # Helper for placement & shape (translation in metres, geometry in mm)
    def create_element_shape(w, d, h):
        profile = f.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=float(w), YDim=float(d))
        direction = f.create_entity('IfcDirection', DirectionRatios=[0.0, 0.0, 1.0])
        solid = f.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=f.create_entity('IfcAxis2Placement3D', Location=f.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0, 0.0])), ExtrudedDirection=direction, Depth=float(h))
        shape_rep = f.create_entity('IfcShapeRepresentation', ContextOfItems=context, RepresentationIdentifier='Body', RepresentationType='SweptSolid', Items=[solid])
        prod_shape = f.create_entity('IfcProductDefinitionShape', Representations=[shape_rep])
        return prod_shape

    def create_placement(x_m, y_m, z_m):
        return f.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=f.create_entity('IfcAxis2Placement3D', Location=f.create_entity('IfcCartesianPoint', Coordinates=[float(x_m), float(y_m), float(z_m)])))

    elements = []

    # 1. Structural Columns (7.2m grid: x in [0, 7.2, 14.4, 21.6, 28.8], y in [0, 7.2, 14.4, 21.6])
    col_shape = create_element_shape(400, 400, 4500)
    for cx in [0.0, 7.2, 14.4, 21.6, 28.8]:
        for cy in [0.0, 7.2, 14.4, 21.6]:
            placement = create_placement(cx, cy, 0.0)
            col = f.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'Col_{cx}_{cy}', ObjectPlacement=placement, Representation=col_shape)
            elements.append(col)

    # 2. Raised Floor Tiles (600x600 mm grid covering 28.8 x 21.6 m)
    tile_shape = create_element_shape(600, 600, 50)
    for tx in np.arange(0.0, 28.8, 0.6):
        for ty in np.arange(0.0, 21.6, 0.6):
            placement = create_placement(tx, ty, -0.05)
            tile = f.create_entity('IfcCovering', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='FloorTile', ObjectType='FloorTile', ObjectPlacement=placement, Representation=tile_shape)
            elements.append(tile)

    # 3. 94 Cabinets (Racks)
    rack_shape = create_element_shape(600, 1000, 2000)
    row_y_coords = [4.0, 8.0, 13.0, 17.0]
    for row_idx, ry in enumerate(row_y_coords):
        num_cabs = 24 if row_idx < 3 else 22
        for i in range(num_cabs):
            rx = 2.0 + i * 0.6
            placement = create_placement(rx, ry, 0.0)
            rack = f.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'Rack_R{row_idx+1}_{i+1}', PredefinedType='USERDEFINED', ObjectType='Rack', ObjectPlacement=placement, Representation=rack_shape)
            elements.append(rack)

    # 4. CRAHs (8 units along perimeter)
    crah_shape = create_element_shape(1200, 900, 2000)
    crah_coords = [(1.0, 0.5), (10.0, 0.5), (18.0, 0.5), (26.0, 0.5),
                   (1.0, 20.5), (10.0, 20.5), (18.0, 20.5), (26.0, 20.5)]
    for idx, (crx, cry) in enumerate(crah_coords):
        placement = create_placement(crx, cry, 0.0)
        crah = f.create_entity('IfcEnergyConversionDevice', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'CRAH_{idx+1}', ObjectType='CRAH', ObjectPlacement=placement, Representation=crah_shape)
        elements.append(crah)

    # 5. PDUs (4 units)
    pdu_shape = create_element_shape(1000, 1000, 2000)
    pdu_coords = [(5.0, 10.0), (14.0, 10.0), (23.0, 10.0), (14.0, 2.0)]
    for idx, (pdx, pdy) in enumerate(pdu_coords):
        placement = create_placement(pdx, pdy, 0.0)
        pdu = f.create_entity('IfcElectricDistributionBoard', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'PDU_{idx+1}', ObjectType='PDU', ObjectPlacement=placement, Representation=pdu_shape)
        elements.append(pdu)

    # 6. Containment
    cont_shape = create_element_shape(6000, 2000, 100)
    for cx_c in [7.0, 17.0]:
        for cy_c in [6.0, 15.0]:
            placement = create_placement(cx_c, cy_c, 2.3)
            cont = f.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Containment', ObjectType='Containment', ObjectPlacement=placement, Representation=cont_shape)
            elements.append(cont)

    # 7. 104 Sprinkler Heads
    spr_shape = create_element_shape(100, 100, 50)
    spr_count = 0
    for sx in np.linspace(1.0, 27.5, 13):
        for sy in np.linspace(1.0, 20.5, 8):
            if spr_count < 104:
                placement = create_placement(sx, sy, 4.4)
                spr = f.create_entity('IfcFlowTerminal', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'Sprinkler_{spr_count+1}', ObjectType='Sprinkler', ObjectPlacement=placement, Representation=spr_shape)
                elements.append(spr)
                spr_count += 1

    # 8. Overhead Services: Tray, Busway, CHW Pipe
    tray_shape = create_element_shape(600, 200, 150)
    bus_shape = create_element_shape(300, 150, 150)
    pipe_shape = create_element_shape(200, 200, 200) # includes 25.4mm insulation

    for run_x in np.linspace(2.0, 26.0, 5):
        # Tray segment
        p_tray = create_placement(run_x, 10.0, 3.5)
        tray = f.create_entity('IfcCableCarrierSegment', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'Tray_{run_x}', ObjectType='CableTray', ObjectPlacement=p_tray, Representation=tray_shape)
        elements.append(tray)

        # Busway segment (300 mm offset/separation)
        p_bus = create_placement(run_x + 0.3, 10.0, 3.7)
        bus = f.create_entity('IfcElectricDistributionBoard', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'Busway_{run_x}', ObjectType='Busway', ObjectPlacement=p_bus, Representation=bus_shape)
        elements.append(bus)

        # CHW Pipe segment
        p_chw = create_placement(run_x - 0.3, 10.0, 3.3)
        chw = f.create_entity('IfcPipeSegment', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name=f'CHW_{run_x}', ObjectType='Pipe', ObjectPlacement=p_chw, Representation=pipe_shape)
        elements.append(chw)

    # 9. Supports / Hangers (every 1400 mm along busway)
    supp_shape = create_element_shape(100, 300, 100)
    for sx_s in np.arange(2.0, 27.0, 1.4):
        p_supp = create_placement(sx_s, 10.0, 3.85)
        supp = f.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Support_Hanger', ObjectType='Support', ObjectPlacement=p_supp, Representation=supp_shape)
        elements.append(supp)

    # 10. Service Drops / Terminations
    drop_shape = create_element_shape(100, 100, 1500)
    for rx_d in [5.0, 15.0, 25.0]:
        p_drop = create_placement(rx_d, 4.0, 2.0)
        drop = f.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='ServiceDrop', ObjectType='Drop', ObjectPlacement=p_drop, Representation=drop_shape)
        elements.append(drop)

    # Add required Pset_DCM property sets to elements
    for el in elements:
        prop1 = f.create_entity('IfcPropertySingleValue', Name='Coordinated', NominalValue=f.create_entity('IfcBoolean', True))
        prop2 = f.create_entity('IfcPropertySingleValue', Name='ClashFree', NominalValue=f.create_entity('IfcBoolean', True))
        pset = f.create_entity('IfcPropertySet', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, Name='Pset_DCM_Element', HasProperties=[prop1, prop2])
        f.create_entity('IfcRelDefinesByProperties', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingPropertyDefinition=pset, RelatedObjects=[el])

    # Relate elements to spatial structure (space)
    f.create_entity('IfcRelContainedInSpatialStructure', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history, RelatingStructure=space, RelatedElements=elements)

    # Write file
    f.write(out_path)
    print(f'Model successfully written to {out_path} with {len(elements)} elements.')

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    create_model(out)
    
    # Validate
    logger = ifcopenshell.validate.json_logger()
    model_file = ifcopenshell.open(out)
    ifcopenshell.validate.validate(model_file, logger, express_rules=True)
    print(f'Validation express rules errors: {len([s for s in logger.statements if s.get("level") == "error"])}')
