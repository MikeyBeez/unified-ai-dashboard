"""
Unified AI Dashboard Server with Anna Integration
Serves dashboards for all AI systems (Cortex_2, Nexus_3, Anna)
"""
from fastapi import FastAPI, Request
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
import httpx
import asyncio
from pathlib import Path
import logging
from datetime import datetime
import json
from websocket_manager import manager, EventChannels, broadcast_system_status, broadcast_task_update

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Unified AI Dashboard",
    description="Central dashboard for all AI systems",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service configuration
SERVICES = {
    "cortex": {
        "name": "Cortex_2",
        "url": "http://localhost:8000",
        "description": "Cognitive Operating System - Knowledge & Memory"
    },
    "nexus": {
        "name": "Nexus_3", 
        "url": "http://localhost:8100",
        "description": "AI Orchestration System - Execution & Coordination"
    },
    "anna": {
        "name": "Anna",
        "url": "http://localhost:8080",
        "description": "Temporal Intelligence System - 5 Organs"
    }
}

# Proxy configuration
PROXY_TIMEOUT = 30.0

# Mount static files
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

@app.get("/", response_class=HTMLResponse)
async def root():
    """Main dashboard page"""
    dashboard_path = static_dir / "dashboard.html"
    if dashboard_path.exists():
        return FileResponse(str(dashboard_path))
    else:
        # Return a simple redirect page
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Unified AI Dashboard</title>
            <meta http-equiv="refresh" content="0; url=/dashboard">
        </head>
        <body>
            <p>Redirecting to dashboard...</p>
        </body>
        </html>
        """)

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    """Serve the unified dashboard"""
    dashboard_path = static_dir / "dashboard.html"
    if dashboard_path.exists():
        return FileResponse(str(dashboard_path))
    else:
        return HTMLResponse(content="Dashboard not found. Please run setup.sh first.")

@app.get("/timeline", response_class=HTMLResponse)
async def timeline():
    """Serve the execution timeline visualization"""
    timeline_path = static_dir / "timeline.html"
    if timeline_path.exists():
        return FileResponse(str(timeline_path))
    else:
        return HTMLResponse(content="Timeline not found. Please check installation.")

@app.get("/task-builder", response_class=HTMLResponse)
async def task_builder():
    """Serve the visual task builder"""
    builder_path = static_dir / "task_builder.html"
    if builder_path.exists():
        return FileResponse(str(builder_path))
    else:
        return HTMLResponse(content="Task builder not found. Please check installation.")

@app.get("/api/services")
async def list_services():
    """List all configured services and their status"""
    services_status = {}
    
    async with httpx.AsyncClient() as client:
        for service_id, service_info in SERVICES.items():
            try:
                response = await client.get(
                    f"{service_info['url']}/health",
                    timeout=2.0
                )
                if response.status_code == 200:
                    health_data = response.json()
                    services_status[service_id] = {
                        **service_info,
                        "status": "online",
                        "health": health_data
                    }
                else:
                    services_status[service_id] = {
                        **service_info,
                        "status": "error",
                        "error": f"HTTP {response.status_code}"
                    }
            except Exception as e:
                services_status[service_id] = {
                    **service_info,
                    "status": "offline",
                    "error": str(e)
                }
    
    return services_status

# Proxy endpoints for Cortex_2
@app.api_route("/api/cortex/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_cortex(request: Request, path: str):
    """Proxy requests to Cortex_2"""
    return await proxy_request(request, "cortex", path)

# Proxy endpoints for Nexus_3
@app.api_route("/api/nexus/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_nexus(request: Request, path: str):
    """Proxy requests to Nexus_3"""
    return await proxy_request(request, "nexus", path)

# Proxy endpoints for Anna
@app.api_route("/api/anna/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_anna(request: Request, path: str):
    """Proxy requests to Anna"""
    return await proxy_request(request, "anna", path)

# Anna-specific endpoints
@app.get("/api/anna/organs/status")
async def get_anna_organs_status():
    """Get status of all Anna organs"""
    organs_status = {}
    organ_ids = ["O1", "O2", "O3", "O4", "O5"]
    
    async with httpx.AsyncClient() as client:
        # Get organs list
        try:
            response = await client.get(f"{SERVICES['anna']['url']}/api/v1/organs")
            if response.status_code == 200:
                organs_data = response.json()
                
                # Get individual organ states
                for organ in organs_data.get("organs", []):
                    organ_id = organ["id"]
                    try:
                        state_response = await client.get(
                            f"{SERVICES['anna']['url']}/api/v1/organs/{organ_id}/state"
                        )
                        if state_response.status_code == 200:
                            organs_status[organ_id] = state_response.json()
                        else:
                            organs_status[organ_id] = {
                                "organ_id": organ_id,
                                "status": "error",
                                "error": f"HTTP {state_response.status_code}"
                            }
                    except Exception as e:
                        organs_status[organ_id] = {
                            "organ_id": organ_id,
                            "status": "offline",
                            "error": str(e)
                        }
        except Exception as e:
            logger.error(f"Failed to get Anna organs: {e}")
            
    return organs_status

@app.get("/api/anna/temporal/overview")
async def get_anna_temporal_overview():
    """Get comprehensive Anna temporal status"""
    overview = {}
    
    async with httpx.AsyncClient() as client:
        # Get temporal metrics
        try:
            metrics_response = await client.get(
                f"{SERVICES['anna']['url']}/api/v1/temporal/metrics"
            )
            if metrics_response.status_code == 200:
                overview["temporal_metrics"] = metrics_response.json()
        except Exception as e:
            overview["temporal_metrics"] = {"error": str(e)}
            
        # Get hormonal state
        try:
            hormones_response = await client.get(
                f"{SERVICES['anna']['url']}/api/v1/hormones"
            )
            if hormones_response.status_code == 200:
                overview["hormonal_state"] = hormones_response.json()
        except Exception as e:
            overview["hormonal_state"] = {"error": str(e)}
            
        # Get phase relationships
        try:
            phase_response = await client.get(
                f"{SERVICES['anna']['url']}/api/v1/temporal/phase"
            )
            if phase_response.status_code == 200:
                overview["phase_relationships"] = phase_response.json()
        except Exception as e:
            overview["phase_relationships"] = {"error": str(e)}
            
    return overview

async def proxy_request(request: Request, service_id: str, path: str):
    """Generic proxy function"""
    if service_id not in SERVICES:
        return JSONResponse(
            status_code=404,
            content={"error": f"Service {service_id} not found"}
        )
    
    service = SERVICES[service_id]
    target_url = f"{service['url']}/{path}"
    
    # Get request body if present
    body = None
    if request.method in ["POST", "PUT"]:
        body = await request.body()
    
    # Forward the request
    async with httpx.AsyncClient(timeout=PROXY_TIMEOUT) as client:
        try:
            response = await client.request(
                method=request.method,
                url=target_url,
                headers={
                    key: value for key, value in request.headers.items()
                    if key.lower() not in ["host", "content-length"]
                },
                content=body,
                params=request.query_params
            )
            
            # Broadcast relevant updates
            if response.headers.get("content-type", "").startswith("application/json"):
                try:
                    response_data = response.json()
                    await broadcast_proxy_update(service_id, path, response_data)
                except:
                    pass
            
            # Return the proxied response
            return JSONResponse(
                content=response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
                status_code=response.status_code,
                headers={
                    key: value for key, value in response.headers.items()
                    if key.lower() not in ["content-encoding", "content-length", "transfer-encoding"]
                }
            )
        except httpx.TimeoutException:
            return JSONResponse(
                status_code=504,
                content={"error": "Request timeout", "service": service_id}
            )
        except Exception as e:
            logger.error(f"Proxy error for {service_id}: {str(e)}")
            return JSONResponse(
                status_code=503,
                content={"error": str(e), "service": service_id}
            )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": len(SERVICES)
    }

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time updates"""
    client_id = await manager.connect(websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            # Handle different message types
            if data.get("type") == "subscribe":
                channel = data.get("channel")
                if channel:
                    await manager.subscribe(client_id, channel)
                    
            elif data.get("type") == "unsubscribe":
                channel = data.get("channel")
                if channel:
                    await manager.unsubscribe(client_id, channel)
                    
            elif data.get("type") == "ping":
                await manager.send_personal_message({
                    "type": "pong",
                    "timestamp": datetime.now().isoformat()
                }, client_id)
                
    except WebSocketDisconnect:
        manager.disconnect(client_id)
        logger.info(f"Client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}")
        manager.disconnect(client_id)

@app.get("/api/websocket/stats")
async def websocket_stats():
    """Get WebSocket connection statistics"""
    return manager.get_connection_stats()

# Update proxy functions to broadcast updates
async def broadcast_proxy_update(service_id: str, path: str, response_data: dict):
    """Broadcast updates from proxied services"""
    # Broadcast system status updates
    if path == "health":
        await broadcast_system_status(service_id, response_data)
    
    # Broadcast task updates
    elif "tasks" in path and "id" in response_data:
        await broadcast_task_update(response_data)
    
    # Broadcast Anna organ updates
    elif service_id == "anna" and "organs" in path:
        await manager.broadcast({
            "type": "anna_organ_update",
            "data": response_data,
            "timestamp": datetime.now().isoformat()
        }, EventChannels.SYSTEM_STATUS.value)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8200)
