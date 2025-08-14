import bpy
from mathutils import Vector
from .x_parser import DirectXParser

def load(context, filepath, import_materials=True, import_textures=True, import_animations=True):
    parser = DirectXParser()
    
    try:
        print(f"Loading DirectX file: {filepath}")
        data = parser.parse_file(filepath)
        
        print(f"Parsed data: {len(data['meshes'])} meshes, {len(data['materials'])} materials")
        print(f"Frames: {len(data.get('frames', []))}, Animation sets: {len(data.get('animation_sets', []))}")
        
        if not data['meshes']:
            print("No meshes found in file")
            return {'FINISHED'}
        
        scene = context.scene
        collection = scene.collection
        
        # Clear existing selection
        bpy.ops.object.select_all(action='DESELECT')
        
        created_objects = []
        armature_obj = None
        
        # Create armature if frames exist
        if import_animations and data.get('frames'):
            armature_obj = create_armature(data['frames'], collection)
            if armature_obj:
                created_objects.append(armature_obj)
                print(f"Created armature: {armature_obj.name}")
        
        for i, mesh_data in enumerate(data['meshes']):
            print(f"Processing mesh {i}: {mesh_data['name']} with {len(mesh_data['vertices'])} vertices and {len(mesh_data['faces'])} faces")
            obj = create_mesh_object(mesh_data, import_materials, data['materials'], armature_obj)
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
            
            # Create animations if available
            if import_animations and armature_obj and data.get('animation_sets'):
                create_animations(armature_obj, data['animation_sets'])
                print(f"Created {len(data['animation_sets'])} animation sets")
        else:
            print("No objects were created")
        
        return {'FINISHED'}
        
    except Exception as e:
        print(f"Error importing DirectX file: {e}")
        import traceback
        traceback.print_exc()
        return {'CANCELLED'}

def create_mesh_object(mesh_data, import_materials, materials_data, armature_obj=None):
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
        
        # Apply skin weights if available and we have an armature
        if armature_obj and mesh_data['skin_weights']:
            apply_skin_weights(obj, mesh_data['skin_weights'], armature_obj)
        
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

def create_armature(frames_data, collection):
    """Create Blender armature from Frame data"""
    try:
        # Create armature
        armature = bpy.data.armatures.new('DirectX_Armature')
        armature_obj = bpy.data.objects.new('DirectX_Armature', armature)
        collection.objects.link(armature_obj)
        
        # Enter edit mode to create bones
        bpy.context.view_layer.objects.active = armature_obj
        bpy.ops.object.mode_set(mode='EDIT')
        
        # Create bones from frames
        bone_map = {}
        for frame in frames_data:
            bone = armature.edit_bones.new(frame['name'])
            
            # Set bone transform from matrix
            transform_matrix = frame['transform_matrix']
            
            # Extract position from matrix
            position = transform_matrix.to_translation()
            bone.head = (position.x, position.z, position.y)  # Swap Y/Z for Blender
            bone.tail = (position.x, position.z + 0.1, position.y)  # Default tail position
            
            bone_map[frame['name']] = bone
            print(f"Created bone: {frame['name']}")
        
        # Set up bone hierarchy (simplified - would need proper parent detection)
        # For now, we'll assume a simple hierarchy
        
        bpy.ops.object.mode_set(mode='OBJECT')
        return armature_obj
        
    except Exception as e:
        print(f"Error creating armature: {e}")
        return None

def apply_skin_weights(mesh_obj, skin_weights_data, armature_obj):
    """Apply skin weights to mesh as vertex groups"""
    try:
        mesh = mesh_obj.data
        
        for skin_weight in skin_weights_data:
            bone_name = skin_weight['bone_name']
            vertex_indices = skin_weight['vertex_indices']
            vertex_weights = skin_weight['vertex_weights']
            
            # Create vertex group for this bone
            if bone_name not in mesh_obj.vertex_groups:
                vertex_group = mesh_obj.vertex_groups.new(name=bone_name)
            else:
                vertex_group = mesh_obj.vertex_groups[bone_name]
            
            # Apply weights to vertices
            for i, vertex_idx in enumerate(vertex_indices):
                if i < len(vertex_weights) and vertex_idx < len(mesh.vertices):
                    weight = vertex_weights[i]
                    vertex_group.add([vertex_idx], weight, 'REPLACE')
            
            print(f"Applied skin weights for bone '{bone_name}': {len(vertex_indices)} vertices")
        
        # Add armature modifier to mesh
        armature_modifier = mesh_obj.modifiers.new(name="Armature", type='ARMATURE')
        armature_modifier.object = armature_obj
        armature_modifier.use_vertex_groups = True
        
        print(f"Added armature modifier to {mesh_obj.name}")
        
    except Exception as e:
        print(f"Error applying skin weights: {e}")

def create_animations(armature_obj, animation_sets_data):
    """Create Blender animations from AnimationSet data"""
    try:
        for anim_set in animation_sets_data:
            # Create action for this animation set
            action = bpy.data.actions.new(name=anim_set['name'])
            
            for animation in anim_set['animations']:
                target_frame = animation['target_frame']
                
                if not target_frame:
                    continue
                
                # Find corresponding bone
                if target_frame not in armature_obj.data.bones:
                    print(f"Warning: Bone '{target_frame}' not found in armature")
                    continue
                
                bone_name = target_frame
                
                # Process each animation key type
                for anim_key in animation['keys']:
                    key_type = anim_key['type']
                    keys = anim_key['keys']
                    
                    if key_type == 0:  # Rotation
                        create_rotation_keyframes(action, bone_name, keys)
                    elif key_type == 1:  # Scale
                        create_scale_keyframes(action, bone_name, keys)
                    elif key_type == 2:  # Position
                        create_location_keyframes(action, bone_name, keys)
            
            # Don't assign the action automatically - let user choose
            print(f"Created animation action: {action.name}")
            
    except Exception as e:
        print(f"Error creating animations: {e}")

def create_rotation_keyframes(action, bone_name, keys):
    """Create rotation keyframes for a bone"""
    try:
        data_path = f'pose.bones["{bone_name}"].rotation_quaternion'
        
        for key in keys:
            frame = key['time']
            if 'rotation' in key:
                quat = key['rotation']  # x, y, z, w format
                
                # Create keyframes for each quaternion component
                for i, component in enumerate(['x', 'y', 'z', 'w']):
                    fc = action.fcurves.new(data_path, index=i)
                    fc.keyframe_points.insert(frame, quat[i])
        
        print(f"Created rotation keyframes for bone: {bone_name}")
        
    except Exception as e:
        print(f"Error creating rotation keyframes for {bone_name}: {e}")

def create_scale_keyframes(action, bone_name, keys):
    """Create scale keyframes for a bone"""
    try:
        data_path = f'pose.bones["{bone_name}"].scale'
        
        for key in keys:
            frame = key['time']
            if 'scale' in key:
                scale = key['scale']  # x, y, z format
                
                # Create keyframes for each scale component
                for i, component in enumerate(['x', 'y', 'z']):
                    fc = action.fcurves.new(data_path, index=i)
                    fc.keyframe_points.insert(frame, scale[i])
        
        print(f"Created scale keyframes for bone: {bone_name}")
        
    except Exception as e:
        print(f"Error creating scale keyframes for {bone_name}: {e}")

def create_location_keyframes(action, bone_name, keys):
    """Create location keyframes for a bone"""
    try:
        data_path = f'pose.bones["{bone_name}"].location'
        
        for key in keys:
            frame = key['time']
            if 'position' in key:
                location = key['position']  # x, y, z format (already swapped for Blender)
                
                # Create keyframes for each location component
                for i, component in enumerate(['x', 'y', 'z']):
                    fc = action.fcurves.new(data_path, index=i)
                    fc.keyframe_points.insert(frame, location[i])
        
        print(f"Created location keyframes for bone: {bone_name}")
        
    except Exception as e:
        print(f"Error creating location keyframes for {bone_name}: {e}")