import asyncio
import aiohttp
import json
from datetime import datetime, timedelta
from typing import Dict, Any

class TodoAPITester:
    def __init__(self, base_url: str = "http://localhost:8004"):
        self.base_url = base_url
        self.session = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def make_request(self, method: str, endpoint: str, **kwargs) -> Dict[Any, Any]:
        """Виконує HTTP запит"""
        url = f"{self.base_url}{endpoint}"
        try:
            async with self.session.request(method, url, **kwargs) as response:
                content = await response.text()
                if response.content_type == 'application/json':
                    data = json.loads(content)
                else:
                    data = {"text": content}
                
                return {
                    "status": response.status,
                    "data": data,
                    "success": 200 <= response.status < 300
                }
        except Exception as e:
            return {
                "status": 0,
                "data": {"error": str(e)},
                "success": False
            }
    
    async def test_root_endpoint(self):
        """Тестує кореневий ендпойнт"""
        print("🧪 Тестування кореневого ендпойнту...")
        result = await self.make_request("GET", "/")
        
        if result["success"]:
            print("✅ Кореневий ендпойнт працює")
            print(f"   Message: {result['data'].get('message', 'N/A')}")
        else:
            print(f"❌ Помилка: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_create_task(self, task_data: Dict[str, Any]) -> int:
        """Тестує створення завдання"""
        print(f"🧪 Створення завдання: {task_data.get('title', 'N/A')}")
        
        result = await self.make_request(
            "POST", "/tasks",
            json=task_data,
            headers={"Content-Type": "application/json"}
        )
        
        if result["success"]:
            task_id = result["data"].get("id")
            print(f"✅ Завдання створено з ID: {task_id}")
            print(f"   Назва: {result['data'].get('title')}")
            print(f"   Статус: {result['data'].get('status')}")
            print(f"   Пріоритет: {result['data'].get('priority')}")
            return task_id
        else:
            print(f"❌ Помилка створення: {result['status']} - {result['data']}")
            return None
    
    async def test_get_all_tasks(self, filters: Dict[str, str] = None):
        """Тестує отримання всіх завдань"""
        print("🧪 Отримання всіх завдань...")
        
        params = filters or {}
        result = await self.make_request("GET", "/tasks", params=params)
        
        if result["success"]:
            tasks = result["data"]
            print(f"✅ Отримано {len(tasks)} завдань")
            for task in tasks[:3]:  # Показуємо перші 3
                print(f"   - ID: {task['id']}, Назва: {task['title']}, Статус: {task['status']}")
            if len(tasks) > 3:
                print(f"   ... та ще {len(tasks) - 3} завдань")
        else:
            print(f"❌ Помилка отримання: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_get_task_by_id(self, task_id: int):
        """Тестує отримання завдання за ID"""
        print(f"🧪 Отримання завдання з ID: {task_id}")
        
        result = await self.make_request("GET", f"/tasks/{task_id}")
        
        if result["success"]:
            task = result["data"]
            print(f"✅ Завдання знайдено:")
            print(f"   Назва: {task.get('title')}")
            print(f"   Опис: {task.get('description', 'Немає')}")
            print(f"   Статус: {task.get('status')}")
            print(f"   Пріоритет: {task.get('priority')}")
        else:
            print(f"❌ Помилка отримання: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_update_task(self, task_id: int, update_data: Dict[str, Any]):
        """Тестує оновлення завдання"""
        print(f"🧪 Оновлення завдання ID: {task_id}")
        
        result = await self.make_request(
            "PUT", f"/tasks/{task_id}",
            json=update_data,
            headers={"Content-Type": "application/json"}
        )
        
        if result["success"]:
            task = result["data"]
            print(f"✅ Завдання оновлено:")
            print(f"   Назва: {task.get('title')}")
            print(f"   Статус: {task.get('status')}")
            print(f"   Пріоритет: {task.get('priority')}")
        else:
            print(f"❌ Помилка оновлення: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_delete_task(self, task_id: int):
        """Тестує видалення завдання"""
        print(f"🧪 Видалення завдання ID: {task_id}")
        
        result = await self.make_request("DELETE", f"/tasks/{task_id}")
        
        if result["success"]:
            print(f"✅ Завдання видалено: {result['data'].get('message')}")
        else:
            print(f"❌ Помилка видалення: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_get_stats(self):
        """Тестує отримання статистики"""
        print("🧪 Отримання статистики...")
        
        result = await self.make_request("GET", "/tasks/stats")
        
        if result["success"]:
            stats = result["data"]
            print("✅ Статистика отримана:")
            print(f"   Всього завдань: {stats.get('total_tasks')}")
            print(f"   За статусом: {stats.get('by_status')}")
            print(f"   За пріоритетом: {stats.get('by_priority')}")
            print(f"   Прострочені: {stats.get('overdue_tasks')}")
            print(f"   Відсоток виконання: {stats.get('completion_rate')}%")
        else:
            print(f"❌ Помилка отримання статистики: {result['status']} - {result['data']}")
        
        return result["success"]
    
    async def test_error_cases(self):
        """Тестує обробку помилок"""
        print("🧪 Тестування обробки помилок...")
        
        # Неіснуючий ID
        result = await self.make_request("GET", "/tasks/999")
        if result["status"] == 404:
            print("✅ Правильно обробляється неіснуючий ID (404)")
        else:
            print(f"❌ Неправильна обробка неіснуючого ID: {result['status']}")
        
        # Негативний ID
        result = await self.make_request("GET", "/tasks/-1")
        if result["status"] == 400:
            print("✅ Правильно обробляється негативний ID (400)")
        else:
            print(f"❌ Неправильна обробка негативного ID: {result['status']}")
        
        # Порожнє завдання
        result = await self.make_request(
            "POST", "/tasks",
            json={"title": ""},
            headers={"Content-Type": "application/json"}
        )
        if result["status"] == 422:
            print("✅ Правильно обробляється порожня назва (422)")
        else:
            print(f"❌ Неправильна обробка порожньої назви: {result['status']}")

async def run_comprehensive_test():
    """Запускає повний набір тестів"""
    print("🚀 Початок комплексного тестування To-Do List API")
    print("=" * 60)
    
    async with TodoAPITester() as tester:
        # Тест кореневого ендпойнту
        await tester.test_root_endpoint()
        print()
        
        # Створення тестових завдань
        tasks_created = []
        
        # Завдання з високим пріоритетом
        task_id1 = await tester.test_create_task({
            "title": "Підготувати презентацію",
            "description": "Створити слайди для зустрічі з клієнтом",
            "priority": "high",
            "due_date": (datetime.now() + timedelta(days=2)).isoformat()
        })
        if task_id1:
            tasks_created.append(task_id1)
        print()
        
        # Завдання зі звичайним пріоритетом
        task_id2 = await tester.test_create_task({
            "title": "Купити продукти",
            "description": "Молоко, хліб, яйця",
            "priority": "medium"
        })
        if task_id2:
            tasks_created.append(task_id2)
        print()
        
        # Просте завдання
        task_id3 = await tester.test_create_task({
            "title": "Подзвонити мамі",
            "priority": "low"
        })
        if task_id3:
            tasks_created.append(task_id3)
        print()
        
        # Отримання всіх завдань
        await tester.test_get_all_tasks()
        print()
        
        if tasks_created:
            await tester.test_get_task_by_id(tasks_created[0])
            print()
        
        if tasks_created:
            await tester.test_update_task(tasks_created[0], {
                "status": "in_progress",
                "description": "Оновлений опис завдання"
            })
            print()
        
        await tester.test_get_all_tasks({"status": "todo"})
        print()
        
        await tester.test_get_all_tasks({"priority": "high"})
        print()
        
        await tester.test_get_stats()
        print()
        
        await tester.test_error_cases()
        print()
        
        if tasks_created:
            await tester.test_delete_task(tasks_created[-1])
            print()
        
        print("📊 Фінальна статистика:")
        await tester.test_get_stats()
    
    print("=" * 60)
    print("✅ Тестування завершено!")

if __name__ == "__main__":
    print("🔧 Для запуску тестів переконайтеся, що сервер працює на порту 8004")
    print("💡 Запустіть спочатку: python todo_app.py")
    print()
    
    try:
        asyncio.run(run_comprehensive_test())
    except KeyboardInterrupt:
        print("\n⚠️ Тестування перервано користувачем")
    except Exception as e:
        print(f"\n❌ Помилка під час тестування: {e}")
