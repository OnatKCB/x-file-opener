import struct
import re
from mathutils import Vector, Matrix

class DirectXParser:
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.meshes = []
        self.materials = []
        self.textures = []
        self.current_mesh = None
        
    def parse_file(self, filepath):
        self.reset()
        
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as file:
            content = file.read()
        
        content = self._remove_comments(content)
        
        self._parse_header(content)
        self._parse_meshes(content)
        self._parse_materials(content)
        
        return {
            'meshes': self.meshes,
            'materials': self.materials,
            'textures': self.textures
        }
    
    def _remove_comments(self, content):
        content = re.sub(r'//.*?\n', '\n', content)
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        return content
    
    def _parse_header(self, content):
        header_pattern = r'xof\s+(\d+)(\d+)(\d+)(\d+)\s+(txt|bin)\s+(\d+)'
        match = re.search(header_pattern, content)
        if match:
            self.version = (int(match.group(1)), int(match.group(2)), 
                          int(match.group(3)), int(match.group(4)))
            self.format = match.group(5)
            self.float_size = int(match.group(6))
    
    def _parse_meshes(self, content):
        mesh_pattern = r'Mesh\s+(\w+)?\s*\{\s*(.*?)\s*\}'
        matches = re.finditer(mesh_pattern, content, re.DOTALL)
        
        for match in matches:
            mesh_name = match.group(1) or f"Mesh_{len(self.meshes)}"
            mesh_data = match.group(2)
            
            mesh = self._parse_mesh_data(mesh_name, mesh_data)
            if mesh:
                self.meshes.append(mesh)
    
    def _parse_mesh_data(self, name, data):
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if not lines:
            return None
            
        try:
            vertex_count = int(lines[0].rstrip(';'))
            vertices = []
            
            print(f"Parsing mesh {name}: {vertex_count} vertices expected")
            
            line_idx = 1
            for i in range(vertex_count):
                if line_idx >= len(lines):
                    break
                    
                vertex_line = lines[line_idx].rstrip(';,')
                # DirectX format uses semicolon separated coordinates
                coords = [float(x.strip()) for x in vertex_line.split(';') if x.strip()]
                
                print(f"Vertex {i}: {vertex_line} -> {coords}")
                
                if len(coords) >= 3:
                    # Swap Y and Z for Blender coordinate system
                    vertices.append(Vector((coords[0], coords[2], coords[1])))
                
                line_idx += 1
            
            print(f"Parsed {len(vertices)} vertices")
            
            # Find face count line
            while line_idx < len(lines) and not lines[line_idx].strip().replace(';', '').isdigit():
                line_idx += 1
            
            if line_idx >= len(lines):
                print("No face data found")
                return {
                    'name': name,
                    'vertices': vertices,
                    'faces': [],
                    'normals': [],
                    'uvs': [],
                    'materials': []
                }
            
            face_count = int(lines[line_idx].rstrip(';'))
            faces = []
            line_idx += 1
            
            print(f"Parsing {face_count} faces")
            
            for i in range(face_count):
                if line_idx >= len(lines):
                    break
                    
                face_line = lines[line_idx].rstrip(';,')
                # Parse face: first number is vertex count, then vertex indices
                parts = face_line.split(';')
                if len(parts) >= 2:
                    vertex_count_in_face = int(parts[0])
                    face_vertices = [int(x) for x in parts[1].split(',') if x.strip()]
                    
                    print(f"Face {i}: {face_line} -> count: {vertex_count_in_face}, vertices: {face_vertices}")
                    
                    if len(face_vertices) >= 3:
                        faces.append(face_vertices)
                
                line_idx += 1
            
            print(f"Parsed {len(faces)} faces")
            
            return {
                'name': name,
                'vertices': vertices,
                'faces': faces,
                'normals': [],
                'uvs': [],
                'materials': []
            }
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing mesh {name}: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _parse_materials(self, content):
        material_pattern = r'Material\s+(\w+)?\s*\{\s*(.*?)\s*\}'
        matches = re.finditer(material_pattern, content, re.DOTALL)
        
        for match in matches:
            material_name = match.group(1) or f"Material_{len(self.materials)}"
            material_data = match.group(2)
            
            material = self._parse_material_data(material_name, material_data)
            if material:
                self.materials.append(material)
    
    def _parse_material_data(self, name, data):
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        material = {
            'name': name,
            'diffuse': (0.8, 0.8, 0.8, 1.0),
            'specular': (0.0, 0.0, 0.0),
            'emissive': (0.0, 0.0, 0.0),
            'power': 0.0,
            'textures': []
        }
        
        try:
            print(f"MATERIAL PARSER VERSION 2.0 - Parsing material: {name}")
            print(f"Material lines: {lines}")
            if lines:
                diffuse_line = lines[0].rstrip(';').strip()
                print(f"Parsing diffuse line: '{diffuse_line}'")
                # Simple semicolon split
                diffuse_values = []
                for part in diffuse_line.split(';'):
                    part = part.strip()
                    if part:
                        try:
                            diffuse_values.append(float(part))
                        except ValueError:
                            print(f"Skipping invalid float: '{part}'")
                
                print(f"Parsed diffuse values: {diffuse_values}")
                if len(diffuse_values) >= 4:
                    material['diffuse'] = tuple(diffuse_values[:4])
                else:
                    print(f"Not enough diffuse values: {len(diffuse_values)}")
            
            if len(lines) > 1:
                power_line = lines[1].rstrip(';')
                material['power'] = float(power_line.strip())
            
            if len(lines) > 2:
                specular_line = lines[2].rstrip(';')
                if ';' in specular_line:
                    specular_values = [float(x.strip()) for x in specular_line.split(';') if x.strip()]
                else:
                    specular_values = [float(x.strip()) for x in specular_line.split(',') if x.strip()]
                if len(specular_values) >= 3:
                    material['specular'] = tuple(specular_values[:3])
            
            if len(lines) > 3:
                emissive_line = lines[3].rstrip(';')
                if ';' in emissive_line:
                    emissive_values = [float(x.strip()) for x in emissive_line.split(';') if x.strip()]
                else:
                    emissive_values = [float(x.strip()) for x in emissive_line.split(',') if x.strip()]
                if len(emissive_values) >= 3:
                    material['emissive'] = tuple(emissive_values[:3])
                    
        except (ValueError, IndexError) as e:
            print(f"Error parsing material {name}: {e}")
        
        return material