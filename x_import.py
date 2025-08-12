import bpy
from mathutils import Vector
from .x_parser import DirectXParser

def load(context, filepath, import_materials=True, import_textures=True):
    parser = DirectXParser()
    
    try:
        print(f"Loading DirectX file: {filepath}")
        data = parser.parse_file(filepath)
        
        print(f"Parsed data: {len(data['meshes'])} meshes, {len(data['materials'])} materials")
        
        if not data['meshes']:
            print("No meshes found in file")
            return {'FINISHED'}
        
        scene = context.scene
        collection = scene.collection
        
        # Clear existing selection
        bpy.ops.object.select_all(action='DESELECT')
        
        created_objects = []
        
        for i, mesh_data in enumerate(data['meshes']):
            print(f"Processing mesh {i}: {mesh_data['name']} with {len(mesh_data['vertices'])} vertices and {len(mesh_data['faces'])} faces")
            obj = create_mesh_object(mesh_data, import_materials, data['materials'])
            if obj:
                collection.objects.link(obj)
                created_objects.append(obj)
                print(f"Successfully created object: {obj.name}")
            else:
                print(f"Failed to create object for mesh: {mesh_data['name']}")
        
        if created_objects:
            # Select and make active
            for obj in created_objects:
                obj.select_set(True)
            context.view_layer.objects.active = created_objects[0]
            
            # Update view layer
            context.view_layer.update()
            
            print(f"Successfully imported {len(created_objects)} objects")
        else:
            print("No objects were created")
        
        return {'FINISHED'}
        
    except Exception as e:
        print(f"Error importing DirectX file: {e}")
        import traceback
        traceback.print_exc()
        return {'CANCELLED'}

def create_mesh_object(mesh_data, import_materials, materials_data):
    if not mesh_data['vertices']:
        print("No vertices found in mesh data")
        return None
    
    mesh_name = mesh_data['name']
    print(f"CREATING MESH VERSION 2.0: {mesh_name}")
    
    # Create new mesh
    mesh = bpy.data.meshes.new(mesh_name)
    
    vertices = [tuple(v) for v in mesh_data['vertices']]
    faces = mesh_data['faces']
    
    print(f"Vertices: {len(vertices)}, Original faces: {len(faces)}")
    
    edges = []
    valid_faces = []
    
    if faces:
        for i, face in enumerate(faces):
            # Validate face indices
            if len(face) >= 3 and all(0 <= idx < len(vertices) for idx in face):
                # Ensure face is properly oriented (counter-clockwise)
                if len(face) == 3:
                    valid_faces.append(face)
                elif len(face) == 4:
                    # Split quad into two triangles
                    valid_faces.append([face[0], face[1], face[2]])
                    valid_faces.append([face[0], face[2], face[3]])
                else:
                    # Fan triangulation for ngons
                    for j in range(1, len(face) - 1):
                        valid_faces.append([face[0], face[j], face[j+1]])
            else:
                print(f"Invalid face {i}: {face} (vertex count: {len(vertices)})")
    
    print(f"Valid faces after processing: {len(valid_faces)}")
    
    try:
        mesh.from_pydata(vertices, edges, valid_faces)
        mesh.update()
        mesh.validate()
        
        print("Basic mesh created successfully - NO CALC_NORMALS_SPLIT!")
        
        obj = bpy.data.objects.new(mesh_name, mesh)
        
        print(f"Successfully created mesh object: {obj.name}")
        
        if import_materials and materials_data:
            create_materials(obj, materials_data)
        
        return obj
        
    except Exception as e:
        print(f"Error creating mesh: {e}")
        import traceback
        traceback.print_exc()
        return None

def create_materials(obj, materials_data):
    for mat_data in materials_data:
        mat = bpy.data.materials.new(name=mat_data['name'])
        mat.use_nodes = True
        
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            diffuse = mat_data['diffuse']
            bsdf.inputs['Base Color'].default_value = diffuse
            
            if len(diffuse) > 3:
                bsdf.inputs['Alpha'].default_value = diffuse[3]
                if diffuse[3] < 1.0:
                    mat.blend_method = 'BLEND'
            
            specular = mat_data['specular']
            if specular:
                bsdf.inputs['Specular IOR Level'].default_value = (specular[0] + specular[1] + specular[2]) / 3.0
            
            emissive = mat_data['emissive']
            if emissive and any(x > 0 for x in emissive):
                bsdf.inputs['Emission Color'].default_value = (*emissive, 1.0)
                bsdf.inputs['Emission Strength'].default_value = 1.0
        
        obj.data.materials.append(mat)