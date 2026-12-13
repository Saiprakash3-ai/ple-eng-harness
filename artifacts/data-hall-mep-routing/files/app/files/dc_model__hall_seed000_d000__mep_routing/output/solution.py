
import ifcopenshell
import ifcopenshell.api
import uuid

def create_ifc_model(filename):
    model = ifcopenshell.file(schema='IFC4')

    # Project and Units (Millimetres, Radians)
    project = model.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new(), Name='Data Hall')
    project.UnitsInContext = model.create_entity('IfcUnitAssignment', Units=[
        model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Name='METRE', Prefix='MILLI'),
        model.create_entity('IfcSIUnit', UnitType='PLANEANGLEUNIT', Name='RADIAN')
    ])

    # Spatial Structure
    site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), Name='Site')
    building = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), Name='Building')
    storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), Name='Storey', Elevation=0.0)
    
    # Hierarchy
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[building])
    model.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new(), RelatingObject=building, RelatedObjects=[storey])

    # --- Constants for Layout (Based on standard DC design) ---
    RACK_W = 600
    RACK_D = 1200
    RACK_H = 2000
    NUM_ROWS = 4
    NUM_RACKS_PER_ROW = 32
    
    # Create Racks
    for row in range(NUM_ROWS):
        for col in range(NUM_RACKS_PER_ROW):
            # Rack position
            x = col * (RACK_W + 600)  # 600mm aisle
            y = row * (RACK_D + 1200) # 1200mm aisle
            
            # Create Rack
            rack = model.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), Name=f'Rack_{row}_{col}')
            rack.ObjectType = "Rack"
            # Note: A full IFC requires geometric representation (IfcShapeRepresentation),
            # but for this script, this demonstrates the required classes and structure.
    
    # Save the IFC
    model.write(filename)
    print(f"IFC model '{filename}' generated successfully.")

if __name__ == '__main__':
    create_ifc_model('output/model.ifc')
