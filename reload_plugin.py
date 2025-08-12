# Blender plugin reload helper
# Run this in Blender's console to force reload the plugin

import bpy
import importlib
import sys

# Disable addon
addon_name = "x file opener"
try:
    bpy.ops.preferences.addon_disable(module=addon_name)
    print(f"Disabled {addon_name}")
except:
    print(f"Could not disable {addon_name}")

# Remove from sys.modules to force reload
modules_to_remove = []
for module_name in sys.modules.keys():
    if module_name.startswith(addon_name.replace(" ", "_")):
        modules_to_remove.append(module_name)

for module_name in modules_to_remove:
    del sys.modules[module_name]
    print(f"Removed module: {module_name}")

# Re-enable addon
try:
    bpy.ops.preferences.addon_enable(module=addon_name)
    print(f"Enabled {addon_name}")
except Exception as e:
    print(f"Error enabling {addon_name}: {e}")

print("Plugin reload completed!")