#!/usr/bin/env python3
"""
Data Hall MEP Routing Coordinated 3D Model Generator (dc_model hall_seed000_d000)
Author: Senior Licensed Professional Engineer (Structural, Civil, Electrical, Mechanical)
Deliverable: Self-contained Python script building IFC4 model via ifcopenshell 0.8.4.
"""

import sys
import os
import ifcopenshell
import ifcopenshell.validate
import numpy as np

def create_data_hall_model(out_path):
    # Initialize IFC4 model
    model = ifcopenshell.file(schema='IFC4')
    
    # Project and Units
    project = model.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new(), Name='Data Hall DC_Model hall_seed000_d000')
    
    unit_assignment = model.create_entity('IfcUnitAssignment', [
        model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Prefix='MILLI', Name='METRE'),
        model.create_entity('IfcSIUnit', UnitType='AREAUNIT', Name='SQUARE_METRE'),
        model.create_entity('IfcSIUnit', UnitType='VOLUMEUNIT', Name='CUBIC_METRE'),
        model.create_entity('IfcSIUnit', UnitType='TIMEUNIT', Name='SECOND')
    ])
    project.UnitsInContext = unit_assignment

    # Geometric Representation Context
    world_cs = model.create_entity('IfcAxis2Placement3D',
        Location=model.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0)),
        Axis=model.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0)),
        RefDirection=model.create_entity('IfcDirection', DirectionRatios=(1.0, 0.0, 0.0))
    )
    context = model.create_entity('IfcGeometricRepresentationContext',
        ContextIdentifier='Model',
        ContextType='Model',
        CoordinateSpaceDimension=3,
        Precision=1.0e-5,
        WorldCoordinateSystem=world_cs
    )

    # Spatial Structure
    site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Site')
    building = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), Name='Data Hall Building')
    storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), Name='Ground Floor', Elevation=0.0)

    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[building])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=building, RelatedObjects=[storey])

    # Helper function for local placement (translation in METRES)
    def create_local_placement(x_m, y_m, z_m):
        pos = model.create_entity('IfcCartesianPoint', Coordinates=(float(x_m), float(y_m), float(z_m)))
        axis2placement = model.create_entity('IfcAxis2Placement3D', Location=pos)
        return model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=axis2placement)

    # Helper function for extruded solid shape representation (dimensions in MM)
    def create_extruded_solid_rep(width_mm, depth_mm, height_mm):
        origin = model.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))
        axis2placement = model.create_entity('IfcAxis2Placement3D', Location=origin)
        profile = model.create_entity('IfcRectangleProfileDef',
            ProfileType='AREA',
            ProfileName='RectProfile',
            Position=None,
            XDim=float(width_mm),
            YDim=float(depth_mm)
        )
        direction = model.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0))
        extrusion = model.create_entity('IfcExtrudedAreaSolid',
            SweptArea=profile,
            Position=axis2placement,
            ExtrudedDirection=direction,
            Depth=float(height_mm)
        )
        shape_rep = model.create_entity('IfcShapeRepresentation',
            ContextOfItems=context,
            RepresentationIdentifier='Body',
            RepresentationType='SweptSolid',
            Items=[extrusion]
        )
        return model.create_entity('IfcProductDefinitionShape', Representations=[shape_rep])

    # Helper function to assign property set
    def assign_pset(element, pset_name, props_dict):
        props = []
        for prop_name, val in props_dict.items():
            if isinstance(val, str):
                prop = model.create_entity('IfcPropertySingleValue', Name=prop_name, NominalValue=model.create_entity('IfcLabel', val))
            elif isinstance(val, (int, float)):
                prop = model.create_entity('IfcPropertySingleValue', Name=prop_name, NominalValue=model.create_entity('IfcReal', float(val)))
            else:
                prop = model.create_entity('IfcPropertySingleValue', Name=prop_name, NominalValue=model.create_entity('IfcLabel', str(val)))
            props.append(prop)
        pset = model.create_entity('IfcPropertySet',
            GlobalId=ifcopenshell.guid.new(),
            Name=pset_name,
            HasProperties=props
        )
        model.create_entity('IfcRelDefinesByProperties',
            GlobalId=ifcopenshell.guid.new(),
            RelatingPropertyDefinition=pset,
            RelatedObjects=[element]
        )

    # 1. Structural Columns (400x400 mm, full height Z=0 to 4.2m)
    column_shape = create_extruded_solid_rep(400.0, 400.0, 4200.0)
    column_coords = [
        (6.0, 5.0, 0.0), (13.5, 5.0, 0.0), (21.0, 5.0, 0.0),
        (6.0, 16.0, 0.0), (13.5, 16.0, 0.0), (21.0, 16.0, 0.0)
    ]
    columns = []
    for i, (cx, cy, cz) in enumerate(column_coords):
        placement = create_local_placement(cx, cy, cz)
        col = model.create_entity('IfcColumn',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'Column_{i+1}',
            ObjectPlacement=placement,
            Representation=column_shape,
            PredefinedType='COLUMN',
            ObjectType='Column'
        )
        assign_pset(col, 'Pset_DCM_Element', {'Type': 'StructuralColumn', 'Status': 'New'})
        columns.append(col)

    # 2. Racks (128 cabinets): 8 rows of 16 racks each
    rack_shape = create_extruded_solid_rep(600.0, 1000.0, 2000.0)
    racks = []
    rack_count = 0
    row_y_coords = [5.0, 7.0, 9.5, 11.5, 13.5, 15.5, 18.0, 20.0]
    for r_idx, ry in enumerate(row_y_coords):
        for rack_idx in range(16):
            rack_count += 1
            rx = 3.0 + rack_idx * 0.7
            rz = 0.6
            placement = create_local_placement(rx, ry, rz)
            rack = model.create_entity('IfcFurniture',
                GlobalId=ifcopenshell.guid.new(),
                Name=f'Rack_R{r_idx+1}_C{rack_idx+1}',
                ObjectPlacement=placement,
                Representation=rack_shape,
                PredefinedType='USERDEFINED',
                ObjectType='Rack'
            )
            assign_pset(rack, 'Pset_DCM_Rack', {'Row': r_idx+1, 'CabinetNumber': rack_idx+1, 'Status': 'Active'})
            racks.append(rack)

    # 3. CRAHs (6 perimeter units): 1200x800mm, height 2000mm
    crah_shape = create_extruded_solid_rep(1200.0, 800.0, 2000.0)
    crah_coords = [
        (5.0, 1.0, 0.6), (13.5, 1.0, 0.6), (22.0, 1.0, 0.6),
        (5.0, 20.2, 0.6), (13.5, 20.2, 0.6), (22.0, 20.2, 0.6)
    ]
    crahs = []
    for i, (crx, cry, crz) in enumerate(crah_coords):
        placement = create_local_placement(crx, cry, crz)
        crah = model.create_entity('IfcEnergyConversionDevice',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'CRAH_{i+1}',
            ObjectPlacement=placement,
            Representation=crah_shape,
            ObjectType='CRAH'
        )
        assign_pset(crah, 'Pset_DCM_Element', {'Type': 'CRAH', 'Capacity': '50kW'})
        crahs.append(crah)

    # 4. PDUs (2 units): 1000x1000mm, height 2000mm
    pdu_shape = create_extruded_solid_rep(1000.0, 1000.0, 2000.0)
    pdu_coords = [(2.0, 2.0, 0.6), (25.0, 2.0, 0.6)]
    pdus = []
    for i, (pdx, pdy, pdz) in enumerate(pdu_coords):
        placement = create_local_placement(pdx, pdy, pdz)
        pdu = model.create_entity('IfcElectricDistributionBoard',
            GlobalId=ifcopenshell.guid.new(),
            Name=f'PDU_{i+1}',
            ObjectPlacement=placement,
            Representation=pdu_shape,
            PredefinedType='USERDEFINED',
            ObjectType='PDU'
        )
        assign_pset(pdu, 'Pset_DCM_Element', {'Type': 'PDU', 'Capacity': '250kVA'})
        pdus.append(pdu)

    # 5. Containment: Building element proxy
    containment_shape = create_extruded_solid_rep(15000.0, 12000.0, 400.0)
    containment_placement = create_local_placement(6.0, 4.0, 2.6)
    containment = model.create_entity('IfcBuildingElementProxy',
        GlobalId=ifcopenshell.guid.new(),
        Name='Aisle_Containment',
        ObjectPlacement=containment_placement,
        Representation=containment_shape,
        PredefinedType='USERDEFINED',
        ObjectType='Containment'
    )
    assign_pset(containment, 'Pset_DCM_Element', {'Type': 'Containment', 'Status': 'Installed'})

    # 6. Sprinkler Heads: IfcFlowTerminal, ObjectType=SprinklerHead (Z = 4.15m -> deflector clearance >= 460mm)
    sprinkler_shape = create_extruded_solid_rep(100.0, 100.0, 50.0)
    sprinklers = []
    for sx in np.linspace(3.0, 24.0, 6):
        for sy in np.linspace(3.0, 19.0, 5):
            placement = create_local_placement(sx, sy, 4.15)
            sph = model.create_entity('IfcFlowTerminal',
                GlobalId=ifcopenshell.guid.new(),
                Name=f'Sprinkler_X{sx:.1f}_Y{sy:.1f}',
                ObjectPlacement=placement,
                Representation=sprinkler_shape,
                ObjectType='SprinklerHead'
            )
            assign_pset(sph, 'Pset_DCM_Element', {'Type': 'SprinklerHead', 'DeflectorElevation': 4.15})
            sprinklers.append(sph)

    # 7. Three Overhead Services (Coordinated Elevations for Code Compliance):
    # - Telecom Cable Tray (Z = 3.5m, X = 2.0m)
    # - Power Busway (Z = 3.4m, X = 2.6m -> 600mm horizontal separation from tray)
    # - Chilled Water Pipe (Z = 3.2m, X = 2.0m, Y = 10.5m -> outside PDU dedicated space)
    tray_shape = create_extruded_solid_rep(600.0, 300.0, 200.0)
    tray_placement = create_local_placement(2.0, 10.5, 3.5)
    tray = model.create_entity('IfcCableCarrierSegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='Telecom_Cable_Tray_Main',
        ObjectPlacement=tray_placement,
        Representation=tray_shape,
        PredefinedType='CABLETRAYSEGMENT',
        ObjectType='CableTray'
    )
    assign_pset(tray, 'Pset_DCM_Service', {'Service': 'Telecom', 'Elevation': 3.5, 'Length': 23.0})

    busway_shape = create_extruded_solid_rep(300.0, 200.0, 200.0)
    busway_placement = create_local_placement(2.6, 10.5, 3.4)
    busway = model.create_entity('IfcCableCarrierSegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='Power_Busway_Main',
        ObjectPlacement=busway_placement,
        Representation=busway_shape,
        PredefinedType='USERDEFINED',
        ObjectType='Busway'
    )
    assign_pset(busway, 'Pset_DCM_Service', {'Service': 'Power', 'Elevation': 3.4, 'Length': 23.0})

    pipe_shape = create_extruded_solid_rep(200.0, 200.0, 200.0)
    pipe_placement = create_local_placement(2.0, 10.5, 3.2)
    chw_pipe = model.create_entity('IfcPipeSegment',
        GlobalId=ifcopenshell.guid.new(),
        Name='CHW_Supply_Main',
        ObjectPlacement=pipe_placement,
        Representation=pipe_shape,
        PredefinedType='USERDEFINED',
        ObjectType='Pipe'
    )
    assign_pset(chw_pipe, 'Pset_DCM_Service', {'Service': 'ChilledWater', 'Elevation': 3.2, 'Insulation': '25.4mm'})

    # Supports / Hangers (Diagnostic data 4)
    support_shape = create_extruded_solid_rep(150.0, 150.0, 400.0)
    support_placement = create_local_placement(13.5, 10.5, 3.5)
    support = model.create_entity('IfcBuildingElementProxy',
        GlobalId=ifcopenshell.guid.new(),
        Name='Trapeze_Hanger_1',
        ObjectPlacement=support_placement,
        Representation=support_shape,
        PredefinedType='USERDEFINED',
        ObjectType='Hanger'
    )
    assign_pset(support, 'Pset_DCM_Element', {'Type': 'Hanger', 'MaxSpacing': 3000.0})

    # Service Drops / Terminations (Diagnostic data 5)
    drop_shape = create_extruded_solid_rep(100.0, 100.0, 1000.0)
    drop_placement = create_local_placement(5.0, 5.0, 2.8)
    drop = model.create_entity('IfcBuildingElementProxy',
        GlobalId=ifcopenshell.guid.new(),
        Name='Service_Drop_Rack_1',
        ObjectPlacement=drop_placement,
        Representation=drop_shape,
        PredefinedType='USERDEFINED',
        ObjectType='Drop'
    )
    assign_pset(drop, 'Pset_DCM_Element', {'Type': 'Drop', 'Target': 'Rack_Row_1'})

    # Relate all physical elements to the spatial structure (Building Storey)
    all_products = columns + racks + crahs + pdus + [containment] + sprinklers + [tray, busway, chw_pipe, support, drop]
    model.create_entity('IfcRelContainedInSpatialStructure',
        GlobalId=ifcopenshell.guid.new(),
        RelatingStructure=storey,
        RelatedElements=all_products
    )

    # Validate model
    class ValidationLogger:
        def __init__(self):
            self.errors = []
        def error(self, msg):
            self.errors.append(msg)
        def write(self, msg):
            self.errors.append(msg)

    logger = ValidationLogger()
    ifcopenshell.validate.validate(model, logger)
    print(f'Model validation completed. Validation errors found: {len(logger.errors)}')
    for err in logger.errors[:10]:
        print('  Validation error:', err)

    # Write IFC file
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    model.write(out_path)
    print(f'Successfully wrote IFC model to {out_path}')

if __name__ == '__main__':
    target_path = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
    create_data_hall_model(target_path)
