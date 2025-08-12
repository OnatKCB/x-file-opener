import bpy

class DIRECTX_PT_ImportExportPanel(bpy.types.Panel):
    bl_label = "DirectX Tools"
    bl_idname = "DIRECTX_PT_import_export"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "DirectX"
    
    def draw(self, context):
        layout = self.layout
        
        col = layout.column()
        col.label(text="Import/Export DirectX Files:")
        
        row = col.row()
        row.scale_y = 1.5
        row.operator("import_scene.directx", text="Import .x File", icon='IMPORT')
        
        row = col.row()
        row.scale_y = 1.5
        row.operator("export_scene.directx", text="Export .x File", icon='EXPORT')
        
        col.separator()
        
        col.label(text="Quick Actions:")
        row = col.row(align=True)
        row.operator("directx.import_quick", text="Quick Import", icon='FILEBROWSER')
        row.operator("directx.export_selected", text="Export Selected", icon='RESTRICT_SELECT_OFF')

class DIRECTX_OT_QuickImport(bpy.types.Operator):
    bl_idname = "directx.import_quick"
    bl_label = "Quick Import DirectX"
    bl_description = "Quick import with default settings"
    
    def execute(self, context):
        bpy.ops.import_scene.directx('INVOKE_DEFAULT')
        return {'FINISHED'}

class DIRECTX_OT_ExportSelected(bpy.types.Operator):
    bl_idname = "directx.export_selected"
    bl_label = "Export Selected Objects"
    bl_description = "Export only selected objects to DirectX file"
    
    def execute(self, context):
        if not any(obj.select_get() for obj in context.scene.objects if obj.type == 'MESH'):
            self.report({'WARNING'}, "No mesh objects selected")
            return {'CANCELLED'}
        
        bpy.ops.export_scene.directx('INVOKE_DEFAULT', export_selected=True)
        return {'FINISHED'}

classes = (
    DIRECTX_PT_ImportExportPanel,
    DIRECTX_OT_QuickImport,
    DIRECTX_OT_ExportSelected,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    for cls in classes:
        bpy.utils.unregister_class(cls)