# Claude MCP Bridge for 3D Modeling Thingy iOS — prototype

This is a proof-of-concept, not a finished production integration. It enables Claude to call a remote MCP server, which queues commands for an add-on polling from Blender iOS while the app is open.

## Included
- `server.py`: remote MCP server + HTTPS REST queue
- `claude_mcp_bridge_ios.py`: Blender add-on; polls the server and executes a small whitelist of commands
- `requirements.txt`
- `render.yaml`: starter deployment configuration for Render

## Important constraints
- This is not tested on a physical iPhone or in 3D Modeling Thingy.
- The add-on must stay active and Blender must remain open/foregrounded. iOS may suspend polling in background.
- This prototype only creates cube, UV sphere, cylinder, deletes objects with `Claude_` prefix, and lists scene objects.
- Do not expose it without a strong random token. Never share your token.
- MCP tools can modify the scene. Review Claude's requested action before approving/using it.
- Render free services may sleep or restart; an in-memory queue is not durable and may cause timeouts.
- `server.py` uses FastMCP's Streamable HTTP endpoint at `/mcp`; deployment needs a public HTTPS URL.

## Deploy using only iPhone (GitHub + Render)
1. Create a GitHub account/repository using github.com in Safari.
2. Upload the files in this folder to the repository.
3. In Render, create a new Web Service from that GitHub repository.
4. Set build command: `pip install -r requirements.txt`
5. Set start command: `uvicorn server:app --host 0.0.0.0 --port $PORT`
6. Add environment variable `BRIDGE_TOKEN` with a long random secret (24+ chars). Save it privately.
7. Deploy. Visit `/health` and confirm `{"ok":true,...}`. Your server URL is the Render HTTPS service URL.

## Install the add-on
1. Download `claude_mcp_bridge_ios.py` to Files on iPhone.
2. In 3D Modeling Thingy: Edit > Preferences > Add-ons > menu > Install from Disk.
3. Select the `.py` file and enable it.
4. In the 3D View, open Sidebar (usually swipe/press N) > Claude MCP.
5. Paste the deployed HTTPS server URL and the same `BRIDGE_TOKEN`.
6. Tap Start Bridge and keep the app open.

## Connect Claude
1. In Claude, open Customize > Connectors > Add > Custom > Web (labels may vary on iOS; web/Desktop is the primary setup route).
2. Server URL: `https://YOUR-RENDER-URL/mcp`
3. Choose API key/Bearer if offered; use the same token. If Claude's UI doesn't offer Bearer/API key setup, the server can be adapted to OAuth or an approved request header.
4. Enable the connector in a chat via + > Connectors.
5. Ask Claude to call `blender_status`, then `create_cube`.

## Test and troubleshooting
- Start the add-on polling first in Blender.
- Claude's MCP tool call can take up to 90 seconds waiting for the phone to pick up the job.
- Check Blender's console for `[Claude MCP]` logs.
- If Claude connector setup rejects auth or `/mcp`, don't weaken security or remove the token; report the exact error and adapt server auth/protocol.
