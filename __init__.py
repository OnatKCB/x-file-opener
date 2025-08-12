bl_info = {
    "name": "DirectX (.x) Import/Export",
    "author": "DirectX Plugin Developer",
    "version": (1, 0, 0),
    "blender": (3, 0, 0),
    "location": "File > Import-Export",
    "description": "Import and export DirectX (.x) files",
    "category": "Import-Export",
}

import bpy
from bpy.props import StringProperty, BoolProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper

from . import x_import
from . import x_export
from . import ui_panel

class ImportDirectX(bpy.types.Operator, ImportHelper):
    bl_idname = "import_scene.directx"
    bl_label = "Import DirectX (.x)"
    bl_description = "Import DirectX (.x) files"
    bl_options = {'PRESET', 'UNDO'}
    
    filename_ext = ".x"
    filter_glob: StringProperty(
        default="*.x",
        options={'HIDDEN'},
        maxlen=255,
    )
    
    import_materials: BoolProperty(
        name="Import Materials",
        description="Import material data",
        default=True,
    )
    
    import_textures: BoolProperty(
        name="Import Textures",
        description="Import texture data",
        default=True,
    )
    
    def execute(self, context):
        return x_import.load(context, self.filepath, self.import_materials, self.import_textures)

class ExportDirectX(bpy.types.Operator, ExportHelper):
    bl_idname = "export_scene.directx"
    bl_label = "Export DirectX (.x)"
    bl_description = "Export DirectX (.x) files"
    bl_options = {'PRESET'}
    
    filename_ext = ".x"
    filter_glob: StringProperty(
        default="*.x",
        options={'HIDDEN'},
        maxlen=255,
    )
    
    export_selected: BoolProperty(
        name="Export Selected",
        description="Export only selected objects",
        default=False,
    )
    
    export_materials: BoolProperty(
        name="Export Materials",
        description="Export material data",
        default=True,
    )
    
    export_textures: BoolProperty(
        name="Export Textures",
        description="Export texture data",
        default=True,
    )
    
    def execute(self, context):
        return x_export.save(context, self.filepath, self.export_selected, self.export_materials, self.export_textures)

def menu_func_import(self, context):
    self.layout.operator(ImportDirectX.bl_idname, text="DirectX (.x)")

def menu_func_export(self, context):
    self.layout.operator(ExportDirectX.bl_idname, text="DirectX (.x)")

classes = (
    ImportDirectX,
    ExportDirectX,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    ui_panel.register()
    bpy.types.TOPBAR_MT_file_import.append(menu_func_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_func_export)

def unregister():
    for cls in classes:
        bpy.utils.unregister_class(cls)
    ui_panel.unregister()
    bpy.types.TOPBAR_MT_file_import.remove(menu_func_import)
    bpy.types.TOPBAR_MT_file_export.remove(menu_func_export)

if __name__ == "__main__":
    register()