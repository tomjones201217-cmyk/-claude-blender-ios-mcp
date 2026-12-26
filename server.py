import os
import time
import secrets
import asyncio
from collections import deque
from typing import Any

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastmcp import FastMCP

TOKEN = os.environ.get("BRIDGE_TOKEN", "")
if len(TOKEN) < 24:
    raise RuntimeError("Set BRIDGE_TOKEN to a long random secret (at least 24 chars).")

mcp = FastMCP("Blender iOS Bridge")
queue = deque()
pending = {}
queue_lock = asyncio.Lock()

async def enqueue_and_wait(command: dict[str, Any]) -> dict[str, Any]:
    job_id = secrets.token_hex(8)
    event = asyncio.Event()
    async with queue_lock:
        queue.append({"id": job_id, "command": command})
        pending[job_id] = {"event": event, "result": None, "created": time.time()}
    try:
        await asyncio.wait_for(event.wait(), timeout=90)
        return pending[job_id]["result"]
    except asyncio.TimeoutError:
        return {"ok": False, "error": "Blender iOS did not answer in 90 seconds. Open the app and start the Claude Bridge add-on polling."}
    finally:
        pending.pop(job_id, None)

@mcp.tool()
async def blender_status() -> dict:
    """Check whether Blender iOS is connected and polling the remote bridge."""
    return await enqueue_and_wait({"action": "status"})

@mcp.tool()
async def create_cube(name: str = "Claude Cube", size: float = 2.0) -> dict:
    """Create a cube in the open Blender iOS scene. Size must be between 0.1 and 20."""
    size = max(0.1, min(float(size), 20.0))
    return await enqueue_and_wait({"action": "create_cube", "name": name[:64], "size": size})

@mcp.tool()
async def create_uv_sphere(name: str = "Claude Sphere", radius: float = 1.0) -> dict:
    """Create a UV sphere in the open Blender iOS scene. Radius must be between 0.1 and 10."""
    radius = max(0.1, min(float(radius), 10.0))
    return await enqueue_and_wait({"action": "create_sphere", "name": name[:64], "radius": radius})

@mcp.tool()
async def create_cylinder(name: str = "Claude Cylinder", radius: float = 1.0, depth: float = 2.0) -> dict:
    """Create a cylinder in the open Blender iOS scene."""
    radius = max(0.1, min(float(radius), 10.0))
    depth = max(0.1, min(float(depth), 20.0))
    return await enqueue_and_wait({"action": "create_cylinder", "name": name[:64], "radius": radius, "depth": depth})

@mcp.tool()
async def delete_claude_objects() -> dict:
    """Delete only objects whose names begin with Claude_. Safe compared with deleting the whole scene."""
    return await enqueue_and_wait({"action": "delete_claude_objects"})

@mcp.tool()
async def list_scene_objects() -> dict:
    """Return names and types of objects currently in the Blender iOS scene."""
    return await enqueue_and_wait({"action": "list_objects"})

app = FastAPI(title="Claude Blender iOS Bridge")

@app.middleware("http")
async def token_auth(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    auth = request.headers.get("authorization", "")
    if auth != f"Bearer {TOKEN}":
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    return await call_next(request)

@app.get("/health")
async def health():
    return {"ok": True, "service": "Claude Blender iOS Bridge"}

@app.get("/blender/next")
async def next_command():
    async with queue_lock:
        if queue:
            return queue.popleft()
    return {"id": None, "command": None}

@app.post("/blender/result")
async def command_result(request: Request):
    body = await request.json()
    job_id = body.get("id")
    async with queue_lock:
        item = pending.get(job_id)
        if item:
            item["result"] = body.get("result", {"ok": False, "error": "No result"})
            item["event"].set()
    return {"received": bool(item)}

app.mount("/mcp", mcp.streamable_http_app())
