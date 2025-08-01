import asyncio
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import List, Dict
import threading

class ProjectManager:
    def __init__(self):
        self.projects: Dict[str, Dict] = {
            "fastapi_users": {
                "name": "FastAPI Users",
                "path": "projects/fastapi_users/main.py",
                "module": "projects.fastapi_users.main:app",
                "port": 8000,
                "description": "Базовий CRUD для користувачів"
            },
            "todo_list": {
                "name": "To-Do List",
                "path": "projects/todo_list/todo_app.py",
                "module": "projects.todo_list.todo_app:app",
                "port": 8001,
                "description": "Система управління завданнями"
            },
            "ecommerce_chat": {
                "name": "E-Commerce Chat",
                "path": "projects/ecommerce_chat/ecommerce_chat_app.py",
                "module": "projects.ecommerce_chat.ecommerce_chat_app:app",
                "port": 8002,
                "description": "Електронна комерція + чат"
            }
        }
        self.processes: List[subprocess.Popen] = []
        self.base_path = Path(__file__).parent

    def check_dependencies(self) -> bool:
        print("Перевірка залежностей...")
        try:
            import fastapi
            import uvicorn
            import pydantic
            print("✅ Всі базові залежності встановлені")
            return True
        except ImportError as e:
            print(f"❌ Відсутня залежність: {e}")
            print("💡 Запустіть: pip install -r requirements.txt")
            return False

    def check_project_files(self) -> bool:
        print("Перевірка файлів проектів...")
        missing_files = []
        
        for project_id, project in self.projects.items():
            file_path = self.base_path / project["path"]
            if not file_path.exists():
                missing_files.append(f"{project['name']}: {project['path']}")
        
        if missing_files:
            print("❌ Відсутні файли:")
            for file in missing_files:
                print(f"   - {file}")
            return False
        
        print("✅ Всі файли проектів знайдені")
        return True

    def start_project(self, project_id: str, project_info: Dict) -> subprocess.Popen:
        print(f"🚀 Запуск {project_info['name']} на порту {project_info['port']}...")
        
        cmd = [
            sys.executable, "-m", "uvicorn",
            project_info["module"],
            "--reload",
            "--host", "127.0.0.1",
            "--port", str(project_info["port"])
        ]
        
        try:
            process = subprocess.Popen(
                cmd,
                cwd=self.base_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
                universal_newlines=True
            )
            return process
        except Exception as e:
            print(f"❌ Помилка запуску {project_info['name']}: {e}")
            return None

    def monitor_process(self, process: subprocess.Popen, project_name: str):
        while process.poll() is None:
            try:
                output = process.stdout.readline()
                if output:
                    print(f"[{project_name}] {output.strip()}")
            except:
                break

    def start_all_projects(self):
        print("=" * 60)
        print("🎯 FastAPI Portfolio - Запуск всіх проектів")
        print("=" * 60)
        
        if not self.check_dependencies():
            return False
            
        if not self.check_project_files():
            return False
        
        print("\n🚀 Запуск проектів...")
        
        for project_id, project_info in self.projects.items():
            process = self.start_project(project_id, project_info)
            if process:
                self.processes.append(process)
                monitor_thread = threading.Thread(
                    target=self.monitor_process,
                    args=(process, project_info['name']),
                    daemon=True
                )
                monitor_thread.start()
                time.sleep(2)
        
        if not self.processes:
            print("❌ Не вдалося запустити жоден проект")
            return False
        
        print("\n⏳ Очікування запуску серверів...")
        time.sleep(5)
        
        self.show_project_info()
        return True

    def show_project_info(self):
        print("\n" + "=" * 60)
        print("✅ Проекти запущені успішно!")
        print("=" * 60)
        
        for project_id, project_info in self.projects.items():
            port = project_info['port']
            print(f"\n📌 {project_info['name']}")
            print(f"   📋 {project_info['description']}")
            print(f"   🌐 Веб-сайт: http://localhost:{port}")
            print(f"   📚 API Docs: http://localhost:{port}/docs")
            print(f"   📖 ReDoc: http://localhost:{port}/redoc")
        
        print(f"\n🎯 Всього запущено проектів: {len(self.processes)}")
        print("\n💡 Корисні команди:")
        print("   - Ctrl+C для зупинки всіх проектів")
        print("   - Відкрийте браузер для перегляду проектів")

    def open_browsers(self):
        print("\n🌐 Відкриття браузерів...")
        time.sleep(2)
        
        for project_info in self.projects.values():
            try:
                webbrowser.open(f"http://localhost:{project_info['port']}/docs")
                time.sleep(1)
            except:
                pass

    def stop_all_projects(self):
        print("\n🛑 Зупинка всіх проектів...")
        
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                try:
                    process.kill()
                except:
                    pass
        
        print("✅ Всі проекти зупинені")

    def run_interactive_menu(self):
        while True:
            print("\n" + "=" * 40)
            print("📋 Меню управління проектами")
            print("=" * 40)
            print("1. 🚀 Запустити всі проекти")
            print("2. 🌐 Відкрити браузери")
            print("3. 📊 Показати статус проектів")
            print("4. 🛑 Зупинити всі проекти")
            print("5. ❌ Вихід")
            
            choice = input("\n👉 Виберіть опцію (1-5): ").strip()
            
            if choice == "1":
                if self.start_all_projects():
                    input("\n⌨️ Натисніть Enter для продовження...")
            elif choice == "2":
                self.open_browsers()
            elif choice == "3":
                self.show_project_status()
            elif choice == "4":
                self.stop_all_projects()
            elif choice == "5":
                self.stop_all_projects()
                print("👋 До побачення!")
                break
            else:
                print("❌ Невірний вибір. Спробуйте ще раз.")

    def show_project_status(self):
        print("\n📊Статус проектів:")
        print("-" * 40)
        
        if not self.processes:
            print("Проекти не запущені")
            return
        
        for i, (project_id, project_info) in enumerate(self.projects.items()):
            if i < len(self.processes):
                process = self.processes[i]
                status = "🟢 Запущений" if process.poll() is None else "🔴 Зупинений"
                print(f"{project_info['name']}: {status} (порт {project_info['port']})")
            else:
                print(f"{project_info['name']}: 🔴 Не запущений")

def main():
    manager = ProjectManager()
    
    if len(sys.argv) > 1 and sys.argv[1] == "--auto":
        print("Автоматичний режим запуску")
        if manager.start_all_projects():
            try:
                threading.Timer(3.0, manager.open_browsers).start()
                
                print("\n⌨️ Натисніть Ctrl+C для зупинки всіх проектів")
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                manager.stop_all_projects()
    else:
        try:
            manager.run_interactive_menu()
        except KeyboardInterrupt:
            print("\n\n🛑 Отримано сигнал переривання")
            manager.stop_all_projects()

if __name__ == "__main__":
    main()
