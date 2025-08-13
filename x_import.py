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
        
        # Apply normals if available
        if mesh_data['normals']:
            apply_custom_normals(obj, mesh_data['normals'])
        
        # Apply vertex colors if available
        if mesh_data['vertex_colors']:
            apply_vertex_colors(obj, mesh_data['vertex_colors'])
        
        # Apply UV layers if available
        if mesh_data.get('uv_layers'):
            apply_uv_layers(obj, mesh_data['uv_layers'])
        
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

def apply_custom_normals(obj, normals):
    """Apply custom normals to mesh"""
    try:
        mesh = obj.data
        if len(normals) == len(mesh.vertices):
            # Create custom normals
            mesh.create_normals_split()
            mesh.validate(clean_customdata=False)
            mesh.update()
            
            # Apply the normals
            normal_data = []
            for loop in mesh.loops:
                if loop.vertex_index < len(normals):
                    normal_data.append(normals[loop.vertex_index])
                else:
                    normal_data.append(Vector((0, 0, 1)))
            
            mesh.normals_split_custom_set(normal_data)
            mesh.use_auto_smooth = True
            print(f"Applied {len(normals)} custom normals")
        else:
            print(f"Normal count mismatch: {len(normals)} normals for {len(mesh.vertices)} vertices")
    except Exception as e:
        print(f"Error applying custom normals: {e}")

def apply_vertex_colors(obj, vertex_colors):
    """Apply vertex colors to mesh"""
    try:
        mesh = obj.data
        
        # Create vertex color attribute
        if not mesh.vertex_colors:
            color_layer = mesh.vertex_colors.new(name="DirectX_Colors")
        else:
            color_layer = mesh.vertex_colors[0]
        
        # Initialize all colors to white
        for loop_idx in range(len(mesh.loops)):
            color_layer.data[loop_idx].color = (1.0, 1.0, 1.0, 1.0)
        
        # Apply vertex colors from DirectX data
        for color_data in vertex_colors:
            vertex_idx = color_data['index']
            color = color_data['color']
            
            # Find all loops that use this vertex
            for loop in mesh.loops:
                if loop.vertex_index == vertex_idx:
                    color_layer.data[loop.index].color = color
        
        print(f"Applied {len(vertex_colors)} vertex colors")
    except Exception as e:
        print(f"Error applying vertex colors: {e}")

def apply_uv_layers(obj, uv_layers):
    """Apply multiple UV layers to mesh"""
    try:
        mesh = obj.data
        
        for layer_idx, layer_data in enumerate(uv_layers):
            layer_name = layer_data['name']
            coords = layer_data['coords']
            
            # Create UV layer
            if layer_idx == 0:
                # Use the default UV layer for the first one
                if mesh.uv_layers:
                    uv_layer = mesh.uv_layers[0]
                else:
                    uv_layer = mesh.uv_layers.new(name=layer_name)
            else:
                uv_layer = mesh.uv_layers.new(name=layer_name)
            
            # Apply UV coordinates
            if len(coords) == len(mesh.vertices):
                for loop in mesh.loops:
                    vertex_idx = loop.vertex_index
                    if vertex_idx < len(coords):
                        uv_layer.data[loop.index].uv = coords[vertex_idx]
                    else:
                        uv_layer.data[loop.index].uv = (0.0, 0.0)
                
                print(f"Applied UV layer '{layer_name}' with {len(coords)} coordinates")
            else:
                print(f"UV coordinate count mismatch for layer '{layer_name}': {len(coords)} coords for {len(mesh.vertices)} vertices")
        
    except Exception as e:
        print(f"Error applying UV layers: {e}")