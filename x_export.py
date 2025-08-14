import bpy
import bmesh
from mathutils import Vector

def save(context, filepath, export_selected=False, export_materials=True, export_textures=True, export_animations=True):
    try:
        if export_selected:
            mesh_objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
            armature_objects = [obj for obj in context.selected_objects if obj.type == 'ARMATURE']
        else:
            mesh_objects = [obj for obj in context.scene.objects if obj.type == 'MESH']
            armature_objects = [obj for obj in context.scene.objects if obj.type == 'ARMATURE']
        
        if not mesh_objects:
            return {'FINISHED'}
        
        with open(filepath, 'w') as file:
            write_header(file)
            
            # Export frames/bones if armatures exist
            if export_animations and armature_objects:
                for armature_obj in armature_objects:
                    write_frames(file, armature_obj)
            
            for obj in mesh_objects:
                write_mesh(file, obj, export_materials, armature_objects)
                
                if export_materials:
                    write_materials(file, obj)
            
            # Export animations if armatures exist
            if export_animations and armature_objects:
                for armature_obj in armature_objects:
                    write_animation_sets(file, armature_obj)
        
        return {'FINISHED'}
        
    except Exception as e:
        print(f"Error exporting DirectX file: {e}")
        return {'CANCELLED'}

def write_header(file):
    file.write("xof 0303txt 0032\n\n")

def write_mesh(file, obj, export_materials=True, armature_objects=None):
    mesh = obj.data
    
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    
    vertices = []
    faces = []
    
    for vert in bm.verts:
        world_coord = obj.matrix_world @ vert.co
        vertices.append((world_coord.x, world_coord.z, world_coord.y))
    
    for face in bm.faces:
        face_indices = [v.index for v in face.verts]
        faces.append(face_indices)
    
    bm.free()
    
    mesh_name = obj.name.replace(' ', '_')
    file.write(f"Mesh {mesh_name} {{\n")
    
    file.write(f"  {len(vertices)};\n")
    for i, vertex in enumerate(vertices):
        separator = "," if i < len(vertices) - 1 else ";"
        file.write(f"  {vertex[0]:.6f};{vertex[1]:.6f};{vertex[2]:.6f}{separator}\n")
    
    file.write(f"  {len(faces)};\n")
    for i, face in enumerate(faces):
        separator = "," if i < len(faces) - 1 else ";"
        face_str = f"  {len(face)};"
        for j, vertex_idx in enumerate(face):
            face_str += f"{vertex_idx}"
            if j < len(face) - 1:
                face_str += ","
        face_str += separator
        file.write(face_str + "\n")
    
    if mesh.uv_layers and len(mesh.uv_layers) > 0:
        # Write all UV layers
        for uv_layer in mesh.uv_layers:
            write_texture_coords_layer(file, mesh, faces, uv_layer)
    
    # Write normals if available
    write_mesh_normals(file, obj)
    
    # Write vertex colors if available
    if mesh.vertex_colors:
        write_vertex_colors(file, mesh)
    
    # Write skin weights if object has armature modifier
    if armature_objects:
        write_skin_weights(file, obj, armature_objects)
    
    if export_materials and mesh.materials:
        write_mesh_material_list(file, mesh, faces)
    
    file.write("}\n\n")

def write_mesh_normals(file, obj):
    """Write mesh normals to DirectX file"""
    mesh = obj.data
    
    # Calculate normals if not present
    mesh.calc_normals_split()
    
    file.write("  MeshNormals {\n")
    file.write(f"    {len(mesh.vertices)};\n")
    
    # Write vertex normals
    for i, vertex in enumerate(mesh.vertices):
        # Get the normal from the vertex
        normal = vertex.normal
        # Transform to world space and swap Y/Z for DirectX
        world_normal = obj.matrix_world.to_3x3() @ normal
        world_normal.normalize()
        
        separator = "," if i < len(mesh.vertices) - 1 else ";"
        file.write(f"    {world_normal.x:.6f};{world_normal.z:.6f};{world_normal.y:.6f}{separator}\n")
    
    # Write face normal indices (same as vertex indices for vertex normals)
    file.write(f"    {len(mesh.polygons)};\n")
    for i, face in enumerate(mesh.polygons):
        separator = "," if i < len(mesh.polygons) - 1 else ";"
        face_str = f"    {len(face.vertices)};"
        for j, vertex_idx in enumerate(face.vertices):
            face_str += f"{vertex_idx}"
            if j < len(face.vertices) - 1:
                face_str += ","
        face_str += separator
        file.write(face_str + "\n")
    
    file.write("  }\n")

def write_vertex_colors(file, mesh):
    """Write vertex colors to DirectX file"""
    color_layer = mesh.vertex_colors[0]
    
    file.write("  MeshVertexColors {\n")
    file.write(f"    {len(mesh.vertices)};\n")
    
    # Create a mapping from vertex index to color
    vertex_colors = {}
    for loop in mesh.loops:
        vertex_idx = loop.vertex_index
        color = color_layer.data[loop.index].color
        vertex_colors[vertex_idx] = color
    
    # Write vertex colors
    for i, vertex in enumerate(mesh.vertices):
        if i in vertex_colors:
            color = vertex_colors[i]
        else:
            color = (1.0, 1.0, 1.0, 1.0)  # Default white
        
        separator = "," if i < len(mesh.vertices) - 1 else ";"
        file.write(f"    {i};{color[0]:.6f};{color[1]:.6f};{color[2]:.6f};{color[3]:.6f}{separator}\n")
    
    file.write("  }\n")

def write_texture_coords_layer(file, mesh, faces, uv_layer):
    """Write texture coordinates for a specific UV layer"""
    file.write("  MeshTextureCoords {\n")
    file.write(f"    {len(mesh.vertices)};\n")
    
    uv_coords = {}
    for loop in mesh.loops:
        vertex_idx = loop.vertex_index
        uv = uv_layer.data[loop.index].uv
        uv_coords[vertex_idx] = (uv.x, 1.0 - uv.y)
    
    for i in range(len(mesh.vertices)):
        if i in uv_coords:
            uv = uv_coords[i]
        else:
            uv = (0.0, 0.0)
        
        separator = "," if i < len(mesh.vertices) - 1 else ";"
        file.write(f"    {uv[0]:.6f};{uv[1]:.6f}{separator}\n")
    
    file.write("  }\n")

def write_texture_coords(file, mesh, faces):
    """Legacy function - write active UV layer only"""
    if mesh.uv_layers.active:
        write_texture_coords_layer(file, mesh, faces, mesh.uv_layers.active)

def write_mesh_material_list(file, mesh, faces):
    if not mesh.materials:
        return
    
    file.write("  MeshMaterialList {\n")
    file.write(f"    {len(mesh.materials)};\n")
    file.write(f"    {len(faces)};\n")
    
    for i, face in enumerate(faces):
        material_idx = 0
        if len(mesh.polygons) > i and mesh.polygons[i].material_index < len(mesh.materials):
            material_idx = mesh.polygons[i].material_index
        
        separator = "," if i < len(faces) - 1 else ";"
        file.write(f"    {material_idx}{separator}\n")
    
    for material in mesh.materials:
        if material:
            write_material_reference(file, material)
    
    file.write("  }\n")

def write_material_reference(file, material):
    file.write(f"    {{{material.name}}}\n")

def write_materials(file, obj):
    mesh = obj.data
    
    for material in mesh.materials:
        if material:
            write_material_definition(file, material)

def write_material_definition(file, material):
    file.write(f"Material {material.name} {{\n")
    
    if material.use_nodes and material.node_tree:
        bsdf = material.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            base_color = bsdf.inputs['Base Color'].default_value
            alpha = bsdf.inputs['Alpha'].default_value
            
            file.write(f"  {base_color[0]:.6f};{base_color[1]:.6f};{base_color[2]:.6f};{alpha:.6f};;\n")
            
            roughness = bsdf.inputs['Roughness'].default_value
            power = max(1.0, (1.0 - roughness) * 128.0)
            file.write(f"  {power:.6f};\n")
            
            specular = bsdf.inputs['Specular IOR Level'].default_value
            file.write(f"  {specular:.6f};{specular:.6f};{specular:.6f};;\n")
            
            emission = bsdf.inputs['Emission Color'].default_value
            file.write(f"  {emission[0]:.6f};{emission[1]:.6f};{emission[2]:.6f};;\n")
        else:
            file.write("  0.800000;0.800000;0.800000;1.000000;;\n")
            file.write("  5.000000;\n")
            file.write("  0.000000;0.000000;0.000000;;\n")
            file.write("  0.000000;0.000000;0.000000;;\n")
    else:
        diffuse = material.diffuse_color
        file.write(f"  {diffuse[0]:.6f};{diffuse[1]:.6f};{diffuse[2]:.6f};1.000000;;\n")
        file.write("  5.000000;\n")
        file.write("  0.000000;0.000000;0.000000;;\n")
        file.write("  0.000000;0.000000;0.000000;;\n")
    
    file.write("}\n\n")

def write_frames(file, armature_obj):
    """Write Frame hierarchy for bones"""
    armature = armature_obj.data
    
    # Build bone hierarchy
    root_bones = [bone for bone in armature.bones if not bone.parent]
    
    for root_bone in root_bones:
        write_frame_hierarchy(file, root_bone, armature_obj)

def write_frame_hierarchy(file, bone, armature_obj):
    """Write a single Frame and its children recursively"""
    file.write(f"Frame {bone.name} {{\n")
    
    # Write FrameTransformMatrix
    file.write("  FrameTransformMatrix {\n")
    
    # Get bone's local matrix
    if bone.parent:
        # Local transform relative to parent
        local_matrix = bone.parent.matrix_local.inverted() @ bone.matrix_local
    else:
        # Root bone uses its matrix directly
        local_matrix = bone.matrix_local
    
    # Convert from Blender to DirectX coordinate system and format
    # DirectX uses row-major order
    matrix_values = []
    for row in range(4):
        for col in range(4):
            matrix_values.append(local_matrix[col][row])  # Transpose for row-major
    
    # Write matrix in DirectX format
    for i in range(4):
        row_str = "    "
        for j in range(4):
            idx = i * 4 + j
            row_str += f"{matrix_values[idx]:.6f}"
            if idx < 15:
                row_str += ","
            else:
                row_str += ";;"
        file.write(row_str + "\n")
    
    file.write("  }\n")
    
    # Write child frames recursively
    for child_bone in bone.children:
        write_frame_hierarchy(file, child_bone, armature_obj)
    
    file.write("}\n\n")

def write_skin_weights(file, mesh_obj, armature_objects):
    """Write SkinWeights for mesh"""
    # Find armature modifier
    armature_modifier = None
    armature_obj = None
    
    for modifier in mesh_obj.modifiers:
        if modifier.type == 'ARMATURE' and modifier.object in armature_objects:
            armature_modifier = modifier
            armature_obj = modifier.object
            break
    
    if not armature_modifier or not armature_obj:
        return
    
    mesh = mesh_obj.data
    
    # Write skin weights for each bone that has vertex groups
    for bone in armature_obj.data.bones:
        if bone.name in mesh_obj.vertex_groups:
            vertex_group = mesh_obj.vertex_groups[bone.name]
            
            # Find vertices affected by this bone
            affected_vertices = []
            weights = []
            
            for vertex in mesh.vertices:
                for group in vertex.groups:
                    if group.group == vertex_group.index and group.weight > 0.001:
                        affected_vertices.append(vertex.index)
                        weights.append(group.weight)
            
            if affected_vertices:
                write_single_skin_weight(file, bone, affected_vertices, weights, armature_obj)

def write_single_skin_weight(file, bone, vertex_indices, weights, armature_obj):
    """Write a single SkinWeights block"""
    file.write("  SkinWeights {\n")
    
    # Bone name
    file.write(f'    "{bone.name}";\n')
    
    # Number of vertices
    file.write(f"    {len(vertex_indices)};\n")
    
    # Vertex indices
    indices_str = "    "
    for i, vertex_idx in enumerate(vertex_indices):
        indices_str += str(vertex_idx)
        if i < len(vertex_indices) - 1:
            indices_str += ","
        else:
            indices_str += ";"
    file.write(indices_str + "\n")
    
    # Weights
    weights_str = "    "
    for i, weight in enumerate(weights):
        weights_str += f"{weight:.6f}"
        if i < len(weights) - 1:
            weights_str += ","
        else:
            weights_str += ";"
    file.write(weights_str + "\n")
    
    # Offset matrix (bone's inverse bind matrix)
    offset_matrix = bone.matrix_local.inverted()
    
    # Convert to DirectX format (row-major)
    matrix_values = []
    for row in range(4):
        for col in range(4):
            matrix_values.append(offset_matrix[col][row])
    
    # Write matrix
    for i in range(4):
        row_str = "    "
        for j in range(4):
            idx = i * 4 + j
            row_str += f"{matrix_values[idx]:.6f}"
            if idx < 15:
                row_str += ","
            else:
                row_str += ";;"
        file.write(row_str + "\n")
    
    file.write("  }\n")

def write_animation_sets(file, armature_obj):
    """Write AnimationSet blocks from Blender actions"""
    # Get all actions that target this armature
    actions_to_export = []
    
    # Current action
    if armature_obj.animation_data and armature_obj.animation_data.action:
        actions_to_export.append(armature_obj.animation_data.action)
    
    # All other actions in the blend file that might be for this armature
    for action in bpy.data.actions:
        if action not in actions_to_export:
            # Simple heuristic: if action has fcurves for pose bones, include it
            for fcurve in action.fcurves:
                if "pose.bones[" in fcurve.data_path:
                    actions_to_export.append(action)
                    break
    
    for action in actions_to_export:
        write_animation_set(file, action, armature_obj)

def write_animation_set(file, action, armature_obj):
    """Write a single AnimationSet"""
    file.write(f"AnimationSet {action.name} {{\n")
    
    # Group fcurves by bone and property
    bone_animations = {}
    
    for fcurve in action.fcurves:
        if "pose.bones[" in fcurve.data_path:
            # Extract bone name
            bone_name_start = fcurve.data_path.find('["') + 2
            bone_name_end = fcurve.data_path.find('"]')
            if bone_name_start > 1 and bone_name_end > bone_name_start:
                bone_name = fcurve.data_path[bone_name_start:bone_name_end]
                
                # Extract property type
                if ".rotation_quaternion" in fcurve.data_path:
                    prop_type = "rotation"
                elif ".scale" in fcurve.data_path:
                    prop_type = "scale"
                elif ".location" in fcurve.data_path:
                    prop_type = "location"
                else:
                    continue
                
                if bone_name not in bone_animations:
                    bone_animations[bone_name] = {}
                if prop_type not in bone_animations[bone_name]:
                    bone_animations[bone_name][prop_type] = []
                
                bone_animations[bone_name][prop_type].append(fcurve)
    
    # Write Animation blocks for each bone
    for bone_name, animations in bone_animations.items():
        if bone_name in armature_obj.data.bones:
            write_animation(file, bone_name, animations)
    
    file.write("}\n\n")

def write_animation(file, bone_name, animations):
    """Write Animation block for a single bone"""
    file.write(f"  Animation {bone_name}_Animation {{\n")
    
    # Reference to the target frame/bone
    file.write(f"    {{{bone_name}}}\n")
    
    # Write AnimationKey blocks for each property type
    for prop_type, fcurves in animations.items():
        if prop_type == "rotation":
            write_rotation_keys(file, fcurves)
        elif prop_type == "scale":
            write_scale_keys(file, fcurves)
        elif prop_type == "location":
            write_location_keys(file, fcurves)
    
    file.write("  }\n")

def write_rotation_keys(file, fcurves):
    """Write rotation AnimationKey (type 0)"""
    if len(fcurves) < 4:
        return
    
    # Sort fcurves by array_index (x, y, z, w)
    sorted_fcurves = sorted(fcurves, key=lambda fc: fc.array_index)
    
    # Collect all unique keyframe times
    all_times = set()
    for fcurve in sorted_fcurves:
        for keyframe in fcurve.keyframe_points:
            all_times.add(int(keyframe.co[0]))
    
    times = sorted(all_times)
    
    file.write("    AnimationKey {\n")
    file.write("      0;\n")  # Type 0 = rotation
    file.write(f"      {len(times)};\n")
    
    for i, time in enumerate(times):
        # Sample quaternion at this time
        quat_values = []
        for fcurve in sorted_fcurves:
            value = fcurve.evaluate(time)
            quat_values.append(value)
        
        # Convert from Blender (x,y,z,w) to DirectX (w,x,y,z) format
        if len(quat_values) >= 4:
            separator = "," if i < len(times) - 1 else ";"
            file.write(f"      {time};4;{quat_values[3]:.6f},{quat_values[0]:.6f},{quat_values[1]:.6f},{quat_values[2]:.6f}{separator}\n")
    
    file.write("    }\n")

def write_scale_keys(file, fcurves):
    """Write scale AnimationKey (type 1)"""
    if len(fcurves) < 3:
        return
    
    sorted_fcurves = sorted(fcurves, key=lambda fc: fc.array_index)
    
    all_times = set()
    for fcurve in sorted_fcurves:
        for keyframe in fcurve.keyframe_points:
            all_times.add(int(keyframe.co[0]))
    
    times = sorted(all_times)
    
    file.write("    AnimationKey {\n")
    file.write("      1;\n")  # Type 1 = scale
    file.write(f"      {len(times)};\n")
    
    for i, time in enumerate(times):
        scale_values = []
        for fcurve in sorted_fcurves:
            value = fcurve.evaluate(time)
            scale_values.append(value)
        
        if len(scale_values) >= 3:
            separator = "," if i < len(times) - 1 else ";"
            file.write(f"      {time};3;{scale_values[0]:.6f},{scale_values[1]:.6f},{scale_values[2]:.6f}{separator}\n")
    
    file.write("    }\n")

def write_location_keys(file, fcurves):
    """Write location AnimationKey (type 2)"""
    if len(fcurves) < 3:
        return
    
    sorted_fcurves = sorted(fcurves, key=lambda fc: fc.array_index)
    
    all_times = set()
    for fcurve in sorted_fcurves:
        for keyframe in fcurve.keyframe_points:
            all_times.add(int(keyframe.co[0]))
    
    times = sorted(all_times)
    
    file.write("    AnimationKey {\n")
    file.write("      2;\n")  # Type 2 = position
    file.write(f"      {len(times)};\n")
    
    for i, time in enumerate(times):
        location_values = []
        for fcurve in sorted_fcurves:
            value = fcurve.evaluate(time)
            location_values.append(value)
        
        # Swap Y and Z for DirectX coordinate system
        if len(location_values) >= 3:
            separator = "," if i < len(times) - 1 else ";"
            file.write(f"      {time};3;{location_values[0]:.6f},{location_values[2]:.6f},{location_values[1]:.6f}{separator}\n")
    
    file.write("    }\n")