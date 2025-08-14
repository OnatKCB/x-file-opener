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
        self.frames = []
        self.animation_sets = []
        self.current_mesh = None
        
    def parse_file(self, filepath):
        self.reset()
        
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as file:
            content = file.read()
        
        content = self._remove_comments(content)
        
        self._parse_header(content)
        self._parse_meshes(content)
        self._parse_materials(content)
        self._parse_mesh_normals(content)
        self._parse_vertex_colors(content)
        self._parse_texture_coords(content)
        self._parse_skin_weights(content)
        self._parse_frames(content)
        self._parse_animation_sets(content)
        
        return {
            'meshes': self.meshes,
            'materials': self.materials,
            'textures': self.textures,
            'frames': self.frames,
            'animation_sets': self.animation_sets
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
                    'uv_layers': [],
                    'vertex_colors': [],
                    'materials': [],
                    'skin_weights': []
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
                'uv_layers': [],
                'vertex_colors': [],
                'materials': [],
                'skin_weights': []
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
    
    def _parse_mesh_normals(self, content):
        """Parse MeshNormals blocks and associate them with meshes"""
        normal_pattern = r'MeshNormals\s*\{\s*(.*?)\s*\}'
        matches = re.finditer(normal_pattern, content, re.DOTALL)
        
        mesh_idx = 0
        for match in matches:
            if mesh_idx < len(self.meshes):
                normal_data = match.group(1)
                normals = self._parse_normal_data(normal_data)
                if normals:
                    self.meshes[mesh_idx]['normals'] = normals
                mesh_idx += 1
    
    def _parse_normal_data(self, data):
        """Parse normal vector data"""
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if not lines:
            return []
            
        try:
            normal_count = int(lines[0].rstrip(';'))
            normals = []
            
            print(f"Parsing {normal_count} normals")
            
            line_idx = 1
            for i in range(normal_count):
                if line_idx >= len(lines):
                    break
                    
                normal_line = lines[line_idx].rstrip(';,')
                coords = [float(x.strip()) for x in normal_line.split(';') if x.strip()]
                
                if len(coords) >= 3:
                    # Swap Y and Z for Blender coordinate system
                    normals.append(Vector((coords[0], coords[2], coords[1])))
                
                line_idx += 1
            
            print(f"Parsed {len(normals)} normals")
            return normals
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing normals: {e}")
            return []
    
    def _parse_vertex_colors(self, content):
        """Parse MeshVertexColors blocks and associate them with meshes"""
        color_pattern = r'MeshVertexColors\s*\{\s*(.*?)\s*\}'
        matches = re.finditer(color_pattern, content, re.DOTALL)
        
        mesh_idx = 0
        for match in matches:
            if mesh_idx < len(self.meshes):
                color_data = match.group(1)
                colors = self._parse_vertex_color_data(color_data)
                if colors:
                    self.meshes[mesh_idx]['vertex_colors'] = colors
                mesh_idx += 1
    
    def _parse_vertex_color_data(self, data):
        """Parse vertex color data"""
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if not lines:
            return []
            
        try:
            color_count = int(lines[0].rstrip(';'))
            colors = []
            
            print(f"Parsing {color_count} vertex colors")
            
            line_idx = 1
            for i in range(color_count):
                if line_idx >= len(lines):
                    break
                    
                color_line = lines[line_idx].rstrip(';,')
                # DirectX vertex colors format: index;r;g;b;a
                parts = color_line.split(';')
                if len(parts) >= 5:
                    try:
                        vertex_idx = int(parts[0])
                        r, g, b, a = float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])
                        colors.append({'index': vertex_idx, 'color': (r, g, b, a)})
                    except ValueError:
                        print(f"Invalid vertex color format: {color_line}")
                
                line_idx += 1
            
            print(f"Parsed {len(colors)} vertex colors")
            return colors
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing vertex colors: {e}")
            return []
    
    def _parse_texture_coords(self, content):
        """Parse MeshTextureCoords blocks for multiple UV layers"""
        texture_pattern = r'MeshTextureCoords\s*\{\s*(.*?)\s*\}'
        matches = re.finditer(texture_pattern, content, re.DOTALL)
        
        mesh_idx = 0
        layer_idx = 0
        
        for match in matches:
            if mesh_idx < len(self.meshes):
                coord_data = match.group(1)
                uv_coords = self._parse_texture_coord_data(coord_data)
                if uv_coords:
                    if 'uv_layers' not in self.meshes[mesh_idx]:
                        self.meshes[mesh_idx]['uv_layers'] = []
                    
                    self.meshes[mesh_idx]['uv_layers'].append({
                        'name': f"UV_Layer_{layer_idx}",
                        'coords': uv_coords
                    })
                    
                    # Keep backward compatibility with the first UV layer
                    if layer_idx == 0:
                        self.meshes[mesh_idx]['uvs'] = uv_coords
                    
                    layer_idx += 1
            
            # Move to next mesh after processing all its UV layers
            # This is a simplified approach - in reality, we'd need better logic
            # to determine when we move to the next mesh
            if layer_idx > 0 and layer_idx % 2 == 0:  # Assume max 2 UV layers per mesh
                mesh_idx += 1
                layer_idx = 0
    
    def _parse_texture_coord_data(self, data):
        """Parse texture coordinate data"""
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if not lines:
            return []
            
        try:
            coord_count = int(lines[0].rstrip(';'))
            coords = []
            
            print(f"Parsing {coord_count} texture coordinates")
            
            line_idx = 1
            for i in range(coord_count):
                if line_idx >= len(lines):
                    break
                    
                coord_line = lines[line_idx].rstrip(';,')
                uv_values = [float(x.strip()) for x in coord_line.split(';') if x.strip()]
                
                if len(uv_values) >= 2:
                    # DirectX UV coordinates (flip V coordinate for Blender)
                    coords.append((uv_values[0], 1.0 - uv_values[1]))
                
                line_idx += 1
            
            print(f"Parsed {len(coords)} texture coordinates")
            return coords
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing texture coordinates: {e}")
            return []
    
    def _parse_skin_weights(self, content):
        """Parse SkinWeights blocks and associate them with meshes"""
        skin_pattern = r'SkinWeights\s*\{([^{}]+)\}'
        matches = re.finditer(skin_pattern, content, re.DOTALL)
        
        mesh_idx = 0
        for match in matches:
            if mesh_idx < len(self.meshes):
                skin_data = match.group(1)
                skin_weights = self._parse_skin_weights_data(skin_data)
                if skin_weights:
                    self.meshes[mesh_idx]['skin_weights'].append(skin_weights)
                mesh_idx += 1
    
    def _parse_skin_weights_data(self, data):
        """Parse SkinWeights data"""
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if len(lines) < 4:
            return None
        
        try:
            # First line: bone name (in quotes)
            bone_name = lines[0].strip('"').rstrip(';')
            
            # Second line: number of vertices affected
            vertex_count = int(lines[1].rstrip(';'))
            
            # Third line: vertex indices
            vertex_indices = []
            if len(lines) > 2:
                indices_line = lines[2].rstrip(';,')
                vertex_indices = [int(x.strip()) for x in indices_line.split(',') if x.strip()]
            
            # Fourth line: vertex weights
            vertex_weights = []
            if len(lines) > 3:
                weights_line = lines[3].rstrip(';,')
                vertex_weights = [float(x.strip()) for x in weights_line.split(',') if x.strip()]
            
            # Remaining lines: offset matrix (4x4)
            matrix_data = []
            for i in range(4, min(len(lines), 8)):  # Up to 4 more lines for matrix
                line = lines[i].rstrip(';,')
                row_values = [float(x.strip()) for x in line.split(',') if x.strip()]
                matrix_data.extend(row_values)
            
            # Parse offset matrix
            offset_matrix = Matrix.Identity(4)
            if len(matrix_data) >= 16:
                # Convert from DirectX row-major to Blender column-major
                matrix_values = [
                    [matrix_data[0], matrix_data[4], matrix_data[8], matrix_data[12]],
                    [matrix_data[1], matrix_data[5], matrix_data[9], matrix_data[13]],
                    [matrix_data[2], matrix_data[6], matrix_data[10], matrix_data[14]],
                    [matrix_data[3], matrix_data[7], matrix_data[11], matrix_data[15]]
                ]
                offset_matrix = Matrix(matrix_values)
            
            print(f"Parsed skin weights for bone '{bone_name}': {vertex_count} vertices")
            
            return {
                'bone_name': bone_name,
                'vertex_indices': vertex_indices,
                'vertex_weights': vertex_weights,
                'offset_matrix': offset_matrix
            }
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing skin weights: {e}")
            return None
    
    def _parse_frames(self, content):
        """Parse Frame hierarchy for bone structure"""
        # Match Frame blocks with proper nesting
        frame_pattern = r'Frame\s+(\w+)?\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'
        matches = re.finditer(frame_pattern, content, re.DOTALL)
        
        for match in matches:
            frame_name = match.group(1) or f"Frame_{len(self.frames)}"
            frame_data = match.group(2)
            
            frame = self._parse_frame_data(frame_name, frame_data)
            if frame:
                self.frames.append(frame)
                print(f"Parsed frame: {frame_name}")
    
    def _parse_frame_data(self, name, data):
        """Parse individual Frame data"""
        frame = {
            'name': name,
            'transform_matrix': Matrix.Identity(4),
            'children': [],
            'mesh_name': None
        }
        
        # Parse FrameTransformMatrix
        matrix_pattern = r'FrameTransformMatrix\s*\{\s*([^}]+)\s*\}'
        matrix_match = re.search(matrix_pattern, data, re.DOTALL)
        if matrix_match:
            matrix_data = matrix_match.group(1)
            frame['transform_matrix'] = self._parse_matrix(matrix_data)
        
        # Check if this frame references a mesh
        mesh_ref_pattern = r'\{([^}]+)\}'
        mesh_matches = re.finditer(mesh_ref_pattern, data)
        for mesh_match in mesh_matches:
            mesh_content = mesh_match.group(1).strip()
            # Simple heuristic: if it looks like a mesh reference
            if any(mesh['name'] == mesh_content for mesh in self.meshes):
                frame['mesh_name'] = mesh_content
                break
        
        return frame
    
    def _parse_matrix(self, matrix_data):
        """Parse 4x4 transformation matrix from DirectX format"""
        try:
            # Remove comments and clean up
            matrix_data = re.sub(r'//.*?\n', '\n', matrix_data)
            matrix_data = matrix_data.replace(',', ' ').replace(';', ' ')
            
            # Extract numbers
            numbers = []
            for token in matrix_data.split():
                try:
                    numbers.append(float(token))
                except ValueError:
                    continue
            
            if len(numbers) >= 16:
                # DirectX uses row-major order, Blender uses column-major
                # Transpose the matrix
                matrix_values = [
                    [numbers[0], numbers[4], numbers[8], numbers[12]],
                    [numbers[1], numbers[5], numbers[9], numbers[13]],
                    [numbers[2], numbers[6], numbers[10], numbers[14]],
                    [numbers[3], numbers[7], numbers[11], numbers[15]]
                ]
                return Matrix(matrix_values)
            else:
                print(f"Invalid matrix data: expected 16 numbers, got {len(numbers)}")
                return Matrix.Identity(4)
        except Exception as e:
            print(f"Error parsing matrix: {e}")
            return Matrix.Identity(4)
    
    def _parse_animation_sets(self, content):
        """Parse AnimationSet blocks"""
        anim_set_pattern = r'AnimationSet\s+(\w+)?\s*\{([^{}]*(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}[^{}]*)*)\}'
        matches = re.finditer(anim_set_pattern, content, re.DOTALL)
        
        for match in matches:
            set_name = match.group(1) or f"AnimationSet_{len(self.animation_sets)}"
            set_data = match.group(2)
            
            anim_set = self._parse_animation_set_data(set_name, set_data)
            if anim_set:
                self.animation_sets.append(anim_set)
                print(f"Parsed animation set: {set_name}")
    
    def _parse_animation_set_data(self, name, data):
        """Parse individual AnimationSet data"""
        anim_set = {
            'name': name,
            'animations': []
        }
        
        # Parse Animation blocks within the set
        anim_pattern = r'Animation\s+(\w+)?\s*\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}'
        matches = re.finditer(anim_pattern, data, re.DOTALL)
        
        for match in matches:
            anim_name = match.group(1) or f"Animation_{len(anim_set['animations'])}"
            anim_data = match.group(2)
            
            animation = self._parse_animation_data(anim_name, anim_data)
            if animation:
                anim_set['animations'].append(animation)
        
        return anim_set if anim_set['animations'] else None
    
    def _parse_animation_data(self, name, data):
        """Parse individual Animation data"""
        animation = {
            'name': name,
            'target_frame': None,
            'keys': []
        }
        
        # Find target frame reference
        frame_ref_pattern = r'\{([^}]+)\}'
        frame_matches = re.finditer(frame_ref_pattern, data)
        for frame_match in frame_matches:
            frame_content = frame_match.group(1).strip()
            # Check if this references a frame
            if any(frame['name'] == frame_content for frame in self.frames):
                animation['target_frame'] = frame_content
                break
        
        # Parse AnimationKey blocks
        key_pattern = r'AnimationKey\s*\{([^{}]+)\}'
        key_matches = re.finditer(key_pattern, data, re.DOTALL)
        
        for key_match in key_matches:
            key_data = key_match.group(1)
            anim_key = self._parse_animation_key_data(key_data)
            if anim_key:
                animation['keys'].append(anim_key)
        
        return animation if animation['keys'] else None
    
    def _parse_animation_key_data(self, data):
        """Parse AnimationKey data"""
        lines = [line.strip() for line in data.split('\n') if line.strip()]
        
        if len(lines) < 3:
            return None
        
        try:
            # First line: key type (0=rotation, 1=scale, 2=position)
            key_type = int(lines[0].rstrip(';'))
            
            # Second line: number of keys
            key_count = int(lines[1].rstrip(';'))
            
            keys = []
            line_idx = 2
            
            for i in range(key_count):
                if line_idx >= len(lines):
                    break
                
                key_line = lines[line_idx].rstrip(';,')
                key = self._parse_single_key(key_line, key_type)
                if key:
                    keys.append(key)
                
                line_idx += 1
            
            return {
                'type': key_type,
                'type_name': ['rotation', 'scale', 'position'][key_type] if key_type < 3 else 'unknown',
                'keys': keys
            }
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing animation key: {e}")
            return None
    
    def _parse_single_key(self, key_line, key_type):
        """Parse a single keyframe"""
        try:
            # Split by semicolon and comma
            parts = key_line.replace(',', ';').split(';')
            parts = [p.strip() for p in parts if p.strip()]
            
            if len(parts) < 2:
                return None
            
            time = int(parts[0])
            values = [float(x) for x in parts[1:]]
            
            key = {
                'time': time,
                'values': values
            }
            
            # Convert based on key type
            if key_type == 0 and len(values) >= 4:  # Rotation (quaternion)
                # DirectX quaternion format: w, x, y, z
                key['rotation'] = (values[1], values[2], values[3], values[0])  # Convert to x,y,z,w
            elif key_type == 1 and len(values) >= 3:  # Scale
                key['scale'] = (values[0], values[1], values[2])
            elif key_type == 2 and len(values) >= 3:  # Position
                # Swap Y and Z for Blender coordinate system
                key['position'] = (values[0], values[2], values[1])
            
            return key
            
        except (ValueError, IndexError) as e:
            print(f"Error parsing single key: {e}")
            return None