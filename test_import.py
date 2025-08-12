import bpy
from x_parser import DirectXParser

# Test the parser directly
def test_parser():
    parser = DirectXParser()
    
    try:
        print("Testing DirectX parser...")
        data = parser.parse_file("test_cube.x")
        
        print(f"Meshes found: {len(data['meshes'])}")
        for i, mesh in enumerate(data['meshes']):
            print(f"  Mesh {i}: {mesh['name']}")
            print(f"    Vertices: {len(mesh['vertices'])}")
            print(f"    Faces: {len(mesh['faces'])}")
            if mesh['vertices']:
                print(f"    First vertex: {mesh['vertices'][0]}")
            if mesh['faces']:
                print(f"    First face: {mesh['faces'][0]}")
        
        print(f"Materials found: {len(data['materials'])}")
        for i, material in enumerate(data['materials']):
            print(f"  Material {i}: {material['name']}")
            print(f"    Diffuse: {material['diffuse']}")
        
        return data
        
    except Exception as e:
        print(f"Parser test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

# Test import in Blender
def test_import():
    print("Testing DirectX import in Blender...")
    
    # Clear existing objects
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    
    # Import test file
    from x_import import load
    
    class MockContext:
        def __init__(self):
            self.scene = bpy.context.scene
            self.view_layer = bpy.context.view_layer
    
    result = load(MockContext(), "test_cube.x", True, True)
    print(f"Import result: {result}")
    
    # Check what objects were created
    objects = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    print(f"Objects created: {len(objects)}")
    for obj in objects:
        print(f"  Object: {obj.name}, Vertices: {len(obj.data.vertices)}, Faces: {len(obj.data.polygons)}")

if __name__ == "__main__":
    # Test parser first
    data = test_parser()
    
    # If parser works, test import
    if data:
        test_import()