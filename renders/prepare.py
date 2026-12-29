from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.STEPControl import STEPControl_Reader
from OCP.StlAPI import StlAPI_Writer

for part in ("Top", "Base"):
    reader = STEPControl_Reader()
    reader.ReadFile(f"../MCAD/CANchovy_Case-PartsCase_{part}.step")
    reader.TransferRoots()
    shape = reader.OneShape()
    BRepMesh_IncrementalMesh(shape, 0.008, False, 0.12, True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    writer.Write(shape, f".cache/{part}.stl")
