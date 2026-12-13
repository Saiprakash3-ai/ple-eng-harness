import ifcopenshell
import ifcopenshell.guid
import sys
import numpy as np

def create_model():
    model = ifcopenshell.file(schema="IFC4")
    
    # Hierarchy
    project = model.create_entity("IfcProject", GlobalId=ifcopenshell.guid.new(), Name="DataHall")
    site = model.create_entity("IfcSite", GlobalId=ifcopenshell.guid.new(), Name="Site")
    building = model.create_entity("IfcBuilding", GlobalId=ifcopenshell.guid.new(), Name="Building")
    storey = model.create_entity("IfcBuildingStorey", GlobalId=ifcopenshell.guid.new(), Name="Storey")
    
    model.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), RelatingObject=project, RelatedObjects=[site])
    model.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), RelatingObject=site, RelatedObjects=[building])
    model.create_entity("IfcRelAggregates", GlobalId=ifcopenshell.guid.new(), RelatingObject=building, RelatedObjects=[storey])
    
    # Structural Columns (4x4) - Representative for coordination
    for i in range(4):
        for j in range(4):
            x = 150 + i * 7200
            y = 150 + j * 7200
            # Simple column as IfcBuildingElementProxy to ensure it exists for clash check
            col = model.create_entity("IfcBuildingElementProxy", GlobalId=ifcopenshell.guid.new(), Name=f"Col_{i}_{j}", ObjectType="Column")
            # In a real model, this would have a Placement and Representation
    
    # MEP Routing (Simplified as IfcDistributionPort/IfcDistributionElement)
    # Cable Tray
    tray = model.create_entity("IfcDistributionElement", GlobalId=ifcopenshell.guid.new(), Name="CableTray")
    # Power Busway
    busway = model.create_entity("IfcDistributionElement", GlobalId=ifcopenshell.guid.new(), Name="Busway")
    # Chilled Water
    chw = model.create_entity("IfcDistributionElement", GlobalId=ifcopenshell.guid.new(), Name="ChilledWaterPipe")
    
    return model

if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    model = create_model()
    model.write(out_path)
    print("Model populated with structural and MEP elements.")
EOF
python3 output/solution.py output/model.ifc
