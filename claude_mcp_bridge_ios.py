bl_info = {
    "name": "Claude MCP Bridge (3D Modeling Thingy iOS)",
    "author": "Prototype generated with ChatGPT",
    "version": (0, 1, 0),
    "blender": (5, 3, 0),
    "location": "View3D > Sidebar > Claude MCP",
    "description": "Poll a remote MCP bridge and apply safe scene commands",
    "category": "3D View",
}

import bpy
import json
import urllib.request
import urllib.error
import time

DEFAULT_SERVER = "https://YOUR-DEPLOYED-SERVER.example.com"
DEFAULT_TOKEN = "PASTE_YOUR_LONG_BRIDGE_TOKEN_HERE"
_polling = False

def http_json(url, token, method="GET", data=None):
    payload = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))

def execute_command(command):
    action = command.get("action")
    if action == "status":
        return {"ok": True, "message": "Blender iOS connected", "objects": len(bpy.context.scene.objects)}
    if action == "create_cube":
        bpy.ops.mesh.primitive_cube_add(size=command.get("size", 2.0))
        obj = bpy.context.object
        obj.name = "Claude_" + command.get("name", "Cube")
        return {"ok": True, "created": obj.name}
    if action == "create_sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=command.get("radius", 1.0), segments=32, ring_count=16)
        obj = bpy.context.object
        obj.name = "Claude_" + command.get("name", "Sphere")
        return {"ok": True, "created": obj.name}
    if action == "create_cylinder":
        bpy.ops.mesh.primitive_cylinder_add(radius=command.get("radius", 1.0), depth=command.get("depth", 2.0), vertices=32)
        obj = bpy.context.object
        obj.name = "Claude_" + command.get("name", "Cylinder")
        return {"ok": True, "created": obj.name}
    if action == "delete_claude_objects":
        targets = [o for o in bpy.context.scene.objects if o.name.startswith("Claude_")]
        for obj in targets:
            bpy.data.objects.remove(obj, do_unlink=True)
        return {"ok": True, "deleted": len(targets)}
    if action == "list_objects":
        return {"ok": True, "objects": [{"name": o.name, "type": o.type} for o in bpy.context.scene.objects]}
    return {"ok": False, "error": "Unsupported action: " + str(action)}

def poll_bridge():
    global _polling
    if not _polling:
        return None
    scene = bpy.context.scene
    server = scene.claude_mcp_server.rstrip("/")
    token = scene.claude_mcp_token
    if not server.startswith("https://") or len(token) < 24:
        print("[Claude MCP] Configure HTTPS server and token in the sidebar.")
        return 5.0
    try:
        job = http_json(server + "/blender/next", token)
        if job.get("id") and job.get("command"):
            try:
                result = execute_command(job["command"])
            except Exception as exc:
                result = {"ok": False, "error": str(exc)}
            http_json(server + "/blender/result", token, "POST", {"id": job["id"], "result": result})
            print("[Claude MCP] Job", job["id"], result)
    except Exception as exc:
        print("[Claude MCP] Network error:", exc)
    return 2.0

class CLAUDE_MCP_OT_start(bpy.types.Operator):
    bl_idname = "claude_mcp.start"
    bl_label = "Start Bridge"
    def execute(self, context):
        global _polling
        _polling = True
        if not bpy.app.timers.is_registered(poll_bridge):
            bpy.app.timers.register(poll_bridge, first_interval=1.0)
        self.report({"INFO"}, "Claude MCP bridge polling started")
        return {"FINISHED"}

class CLAUDE_MCP_OT_stop(bpy.types.Operator):
    bl_idname = "claude_mcp.stop"
    bl_label = "Stop Bridge"
    def execute(self, context):
        global _polling
        _polling = False
        self.report({"INFO"}, "Bridge will stop polling")
        return {"FINISHED"}

class CLAUDE_MCP_PT_panel(bpy.types.Panel):
    bl_label = "Claude MCP Bridge"
    bl_idname = "CLAUDE_MCP_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Claude MCP"
    def draw(self, context):
        layout = self.layout
        scene = context.scene
        layout.prop(scene, "claude_mcp_server")
        layout.prop(scene, "claude_mcp_token")
        layout.operator("claude_mcp.start", icon="PLAY")
        layout.operator("claude_mcp.stop", icon="PAUSE")
        layout.label(text="Keep Blender open and foregrounded")
        layout.label(text="Prototype: primitive shapes only")

classes = (CLAUDE_MCP_OT_start, CLAUDE_MCP_OT_stop, CLAUDE_MCP_PT_panel)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.claude_mcp_server = bpy.props.StringProperty(name="Server URL", default=DEFAULT_SERVER)
    bpy.types.Scene.claude_mcp_token = bpy.props.StringProperty(name="Bridge Token", default=DEFAULT_TOKEN, subtype="PASSWORD")

def unregister():
    global _polling
    _polling = False
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    del bpy.types.Scene.claude_mcp_server
    del bpy.types.Scene.claude_mcp_token

if __name__ == "__main__":
    register()
