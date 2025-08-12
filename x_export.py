import bpy
import bmesh
from mathutils import Vector

def save(context, filepath, export_selected=False, export_materials=True, export_textures=True):
    try:
        if export_selected:
            objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
        else:
            objects = [obj for obj in context.scene.objects if obj.type == 'MESH']
        
        if not objects:
            return {'FINISHED'}
        
        with open(filepath, 'w') as file:
            write_header(file)
            
            for obj in objects:
                write_mesh(file, obj, export_materials)
                
                if export_materials:
                    write_materials(file, obj)
        
        return {'FINISHED'}
        
    except Exception as e:
        print(f"Error exporting DirectX file: {e}")
        return {'CANCELLED'}

def write_header(file):
    file.write("xof 0303txt 0032\n\n")

def write_mesh(file, obj, export_materials=True):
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
        write_texture_coords(file, mesh, faces)
    
    if export_materials and mesh.materials:
        write_mesh_material_list(file, mesh, faces)
    
    file.write("}\n\n")

def write_texture_coords(file, mesh, faces):
    uv_layer = mesh.uv_layers.active.data
    
    file.write("  MeshTextureCoords {\n")
    file.write(f"    {len(mesh.vertices)};\n")
    
    uv_coords = {}
    for loop in mesh.loops:
        vertex_idx = loop.vertex_index
        uv = uv_layer[loop.index].uv
        uv_coords[vertex_idx] = (uv.x, 1.0 - uv.y)
    
    for i in range(len(mesh.vertices)):
        if i in uv_coords:
            uv = uv_coords[i]
        else:
            uv = (0.0, 0.0)
        
        separator = "," if i < len(mesh.vertices) - 1 else ";"
        file.write(f"    {uv[0]:.6f};{uv[1]:.6f}{separator}\n")
    
    file.write("  }\n")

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