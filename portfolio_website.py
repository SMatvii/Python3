from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import subprocess
import sys
import asyncio
import json
from pathlib import Path
from typing import List, Dict, Optional
import psutil
import uvicorn

app = FastAPI(title="FastAPI Portfolio", version="1.0.0")

class ProjectStatus(BaseModel):
    name: str
    status: str
    port: int
    description: str
    pid: Optional[int] = None
    url: str
    docs_url: str

class ProjectManager:
    def __init__(self):
        self.projects = {
            "fastapi_users": {
                "name": "FastAPI Users",
                "module": "projects.fastapi_users.main:app",
                "port": 8000,
                "description": "CRUD для користувачів",
                "process": None
            },
            "todo_list": {
                "name": "To-Do List",
                "module": "projects.todo_list.todo_app:app",
                "port": 8001,
                "description": "Система управління завданнями",
                "process": None
            },
            "ecommerce_chat": {
                "name": "E-Commerce Chat",
                "module": "projects.ecommerce_chat.ecommerce_chat_app:app",
                "port": 8002,
                "description": "Електронна комерція + чат",
                "process": None
            }
        }

    async def start_project(self, project_id: str) -> bool:
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        
        if project["process"] and project["process"].poll() is None:
            return True
        
        cmd = [sys.executable, "-m", "uvicorn", project["module"], "--reload", "--host", "127.0.0.1", "--port", str(project["port"])]
        
        try:
            process = subprocess.Popen(cmd, cwd=Path(__file__).parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            project["process"] = process
            return True
        except:
            return False

    async def stop_project(self, project_id: str) -> bool:
        if project_id not in self.projects:
            return False
        
        project = self.projects[project_id]
        process = project["process"]
        
        if process and process.poll() is None:
            try:
                process.terminate()
                process.wait(timeout=5)
                return True
            except:
                try:
                    process.kill()
                    return True
                except:
                    return False
        return True

    def get_project_status(self, project_id: str) -> ProjectStatus:
        project = self.projects[project_id]
        process = project["process"]
        
        if process and process.poll() is None:
            status = "running"
            pid = process.pid
        else:
            status = "stopped"
            pid = None
        
        return ProjectStatus(
            name=project["name"],
            status=status,
            port=project["port"],
            description=project["description"],
            pid=pid,
            url=f"http://localhost:{project['port']}",
            docs_url=f"http://localhost:{project['port']}/docs"
        )

    def get_all_statuses(self) -> List[ProjectStatus]:
        return [self.get_project_status(pid) for pid in self.projects.keys()]

manager = ProjectManager()

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

websocket_manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    return HTMLResponse(content="""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>FastAPI Portfolio</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea, #764ba2); min-height: 100vh; color: #333; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { text-align: center; color: white; margin-bottom: 30px; }
        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .controls { display: flex; justify-content: center; gap: 15px; margin-bottom: 30px; }
        .btn { padding: 12px 24px; border: none; border-radius: 8px; font-size: 16px; font-weight: bold; cursor: pointer; transition: all 0.3s ease; text-decoration: none; display: inline-block; }
        .btn-primary { background: #4CAF50; color: white; }
        .btn-danger { background: #f44336; color: white; }
        .btn-info { background: #2196F3; color: white; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(0,0,0,0.2); }
        .projects-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(350px, 1fr)); gap: 25px; margin-bottom: 30px; }
        .project-card { background: white; border-radius: 15px; padding: 25px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); transition: transform 0.3s ease; }
        .project-card:hover { transform: translateY(-5px); }
        .project-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
        .project-name { font-size: 1.4em; font-weight: bold; color: #333; }
        .status { padding: 8px 16px; border-radius: 20px; font-size: 0.9em; font-weight: bold; }
        .status.running { background: #d4edda; color: #155724; }
        .status.stopped { background: #f8d7da; color: #721c24; }
        .project-description { color: #666; margin-bottom: 20px; line-height: 1.5; }
        .project-info { background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        .project-info p { margin: 5px 0; font-size: 0.9em; }
        .project-actions { display: flex; gap: 10px; flex-wrap: wrap; }
        .btn-sm { padding: 8px 16px; font-size: 14px; }
        .btn-success { background: #28a745; color: white; }
        .btn-secondary { background: #6c757d; color: white; }
        .system-info { background: white; border-radius: 15px; padding: 20px; margin-top: 20px; box-shadow: 0 5px 15px rgba(0,0,0,0.1); }
        .loading { text-align: center; padding: 20px; color: #666; }
        .notification { position: fixed; top: 20px; right: 20px; padding: 15px 20px; background: #28a745; color: white; border-radius: 8px; box-shadow: 0 5px 15px rgba(0,0,0,0.2); z-index: 1000; transform: translateX(400px); transition: transform 0.3s ease; }
        .notification.show { transform: translateX(0); }
        @media (max-width: 768px) { .controls { flex-direction: column; align-items: center; } .projects-grid { grid-template-columns: 1fr; } .project-actions { justify-content: center; } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>FastAPI Portfolio</h1>
        </div>
        <div class="controls">
            <button class="btn btn-primary" onclick="startAllProjects()">🚀 Запустити всі</button>
            <button class="btn btn-danger" onclick="stopAllProjects()">🛑 Зупинити всі</button>
            <button class="btn btn-info" onclick="refreshStatus()">🔄 Оновити</button>
        </div>
        <div id="projects-container" class="projects-grid">
            <div class="loading">⏳ Завантаження проектів...</div>
        </div>
        <div class="system-info">
            <h3>📊 Системна інформація</h3>
            <div id="system-stats">Завантаження...</div>
        </div>
    </div>
    <div id="notification" class="notification"></div>
    <script>
        let ws;
        function connectWebSocket() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            ws = new WebSocket(`${protocol}//${window.location.host}/ws`);
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                if (data.type === 'status_update') updateProjectsDisplay(data.projects);
            };
            ws.onclose = function() { setTimeout(connectWebSocket, 3000); };
        }
        function showNotification(message, type = 'success') {
            const notification = document.getElementById('notification');
            notification.textContent = message;
            notification.className = `notification show ${type}`;
            setTimeout(() => notification.classList.remove('show'), 3000);
        }
        async function loadProjects() {
            try {
                const response = await fetch('/api/projects/status');
                const projects = await response.json();
                updateProjectsDisplay(projects);
            } catch (error) {
                showNotification('Помилка завантаження проектів', 'error');
            }
        }
        function updateProjectsDisplay(projects) {
            const container = document.getElementById('projects-container');
            container.innerHTML = projects.map(project => `
                <div class="project-card">
                    <div class="project-header">
                        <div class="project-name">${project.name}</div>
                        <div class="status ${project.status}">${project.status === 'running' ? '🟢 Запущений' : '🔴 Зупинений'}</div>
                    </div>
                    <div class="project-description">${project.description}</div>
                    <div class="project-info">
                        <p><strong>Порт:</strong> ${project.port}</p>
                        <p><strong>URL:</strong> <a href="${project.url}" target="_blank">${project.url}</a></p>
                        <p><strong>Документація:</strong> <a href="${project.docs_url}" target="_blank">${project.docs_url}</a></p>
                        ${project.pid ? `<p><strong>PID:</strong> ${project.pid}</p>` : ''}
                    </div>
                    <div class="project-actions">
                        ${project.status === 'stopped' ? 
                            `<button class="btn btn-success btn-sm" onclick="startProject('${getProjectId(project.name)}')">▶️ Запустити</button>` :
                            `<button class="btn btn-danger btn-sm" onclick="stopProject('${getProjectId(project.name)}')">⏹️ Зупинити</button>`
                        }
                        <a href="${project.url}" target="_blank" class="btn btn-info btn-sm">🌐 Відкрити</a>
                        <a href="${project.docs_url}" target="_blank" class="btn btn-secondary btn-sm">📚 Docs</a>
                    </div>
                </div>
            `).join('');
        }
        function getProjectId(name) {
            const mapping = {'FastAPI Users': 'fastapi_users', 'To-Do List': 'todo_list', 'E-Commerce Chat': 'ecommerce_chat'};
            return mapping[name] || name.toLowerCase().replace(/\\s+/g, '_');
        }
        async function startProject(projectId) {
            try {
                const response = await fetch(`/api/projects/${projectId}/start`, {method: 'POST'});
                const result = await response.json();
                if (result.success) {
                    showNotification(`Проект запущений: ${projectId}`);
                    setTimeout(loadProjects, 2000);
                } else {
                    showNotification(`Помилка запуску: ${result.error}`, 'error');
                }
            } catch (error) {
                showNotification('Помилка запуску проекту', 'error');
            }
        }
        async function stopProject(projectId) {
            try {
                const response = await fetch(`/api/projects/${projectId}/stop`, {method: 'POST'});
                const result = await response.json();
                if (result.success) {
                    showNotification(`Проект зупинений: ${projectId}`);
                    setTimeout(loadProjects, 1000);
                } else {
                    showNotification(`Помилка зупинки: ${result.error}`, 'error');
                }
            } catch (error) {
                showNotification('Помилка зупинки проекту', 'error');
            }
        }
        async function startAllProjects() {
            try {
                await fetch('/api/projects/start-all', {method: 'POST'});
                showNotification('Запуск всіх проектів...');
                setTimeout(loadProjects, 3000);
            } catch (error) {
                showNotification('Помилка запуску всіх проектів', 'error');
            }
        }
        async function stopAllProjects() {
            try {
                await fetch('/api/projects/stop-all', {method: 'POST'});
                showNotification('Зупинка всіх проектів...');
                setTimeout(loadProjects, 2000);
            } catch (error) {
                showNotification('Помилка зупинки всіх проектів', 'error');
            }
        }
        function refreshStatus() {
            loadProjects();
            showNotification('Статус оновлено');
        }
        async function loadSystemInfo() {
            try {
                const response = await fetch('/api/system/info');
                const info = await response.json();
                document.getElementById('system-stats').innerHTML = `
                    <p>🖥️ <strong>CPU:</strong> ${info.cpu_percent}%</p>
                    <p>💾 <strong>Пам'ять:</strong> ${info.memory_percent}%</p>
                    <p>🐍 <strong>Python:</strong> ${info.python_version}</p>
                    <p>⚡ <strong>FastAPI Manager:</strong> Порт ${info.manager_port}</p>
                `;
            } catch (error) {
                document.getElementById('system-stats').innerHTML = 'Помилка завантаження системної інформації';
            }
        }
        document.addEventListener('DOMContentLoaded', function() {
            loadProjects();
            loadSystemInfo();
            connectWebSocket();
            setInterval(loadProjects, 10000);
            setInterval(loadSystemInfo, 30000);
        });
    </script>
</body>
</html>""")

@app.get("/api/projects/status")
async def get_projects_status():
    return manager.get_all_statuses()

@app.post("/api/projects/{project_id}/start")
async def start_project_api(project_id: str):
    success = await manager.start_project(project_id)
    if success:
        await websocket_manager.broadcast(json.dumps({
            "type": "status_update",
            "projects": [status.dict() for status in manager.get_all_statuses()]
        }))
        return {"success": True, "message": f"Проект {project_id} запущений"}
    else:
        raise HTTPException(status_code=400, detail=f"Не вдалося запустити {project_id}")

@app.post("/api/projects/{project_id}/stop")
async def stop_project_api(project_id: str):
    success = await manager.stop_project(project_id)
    if success:
        await websocket_manager.broadcast(json.dumps({
            "type": "status_update",
            "projects": [status.dict() for status in manager.get_all_statuses()]
        }))
        return {"success": True, "message": f"Проект {project_id} зупинений"}
    else:
        raise HTTPException(status_code=400, detail=f"Не вдалося зупинити {project_id}")

@app.post("/api/projects/start-all")
async def start_all_projects():
    results = []
    for project_id in manager.projects.keys():
        success = await manager.start_project(project_id)
        results.append({"project": project_id, "success": success})
        await asyncio.sleep(1)
    
    await websocket_manager.broadcast(json.dumps({
        "type": "status_update",
        "projects": [status.dict() for status in manager.get_all_statuses()]
    }))
    
    return {"results": results}

@app.post("/api/projects/stop-all")
async def stop_all_projects():
    results = []
    for project_id in manager.projects.keys():
        success = await manager.stop_project(project_id)
        results.append({"project": project_id, "success": success})
        
    await websocket_manager.broadcast(json.dumps({
        "type": "status_update",
        "projects": [status.dict() for status in manager.get_all_statuses()]
    }))
    
    return {"results": results}

@app.get("/api/system/info")
async def get_system_info():
    import platform
    
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
    except:
        cpu_percent = 0
        memory_percent = 0
    
    return {
        "cpu_percent": round(cpu_percent, 1),
        "memory_percent": round(memory_percent, 1),
        "python_version": platform.python_version(),
        "manager_port": 9000
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket_manager.connect(websocket)
    try:
        while True:
            await asyncio.sleep(5)
            projects_status = manager.get_all_statuses()
            await websocket.send_text(json.dumps({
                "type": "status_update",
                "projects": [status.dict() for status in projects_status]
            }))
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9000, log_level="info")