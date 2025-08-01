import asyncio
import aiohttp
import json
import time
from typing import Dict, List, Any
from decimal import Decimal

class ECommerceAPITester:
    def __init__(self, base_url: str = "http://localhost:8005"):
        self.base_url = base_url
        self.session = None
        self.created_users = []
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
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
    
    def print_separator(self, title: str):
        print(f"\n{'='*60}")
        print(f"🧪 {title}")
        print('='*60)
    
    async def test_root_endpoint(self):
        print("🧪 Тестування головної сторінки...")
        result = await self.make_request("GET", "/")
        
        if result["success"]:
            print("✅ Головна сторінка доступна")
            print(f"   Статус: {result['status']}")
        else:
            print(f"❌ Помилка доступу: {result['status']}")
        
        return result["success"]
    
    async def test_create_user_with_orders(self):
        self.print_separator("СТВОРЕННЯ КОРИСТУВАЧІВ З ЗАМОВЛЕННЯМИ")
        
        test_users = [
            {
                "name": "Олександр Коваленко",
                "email": "oleksandr@example.com",
                "orders": [
                    {
                        "product_name": "Смартфон Samsung Galaxy S24",
                        "quantity": 1,
                        "unit_price": 28000.00
                    },
                    {
                        "product_name": "Чохол для телефону",
                        "quantity": 2,
                        "unit_price": 500.00
                    }
                ]
            },
            {
                "name": "Марія Іваненко",
                "email": "maria@example.com",
                "orders": [
                    {
                        "product_name": "Ноутбук Apple MacBook Pro",
                        "quantity": 1,
                        "unit_price": 55000.00
                    }
                ]
            },
            {
                "name": "Петро Сидоренко",
                "email": "petro@example.com",
                "orders": [
                    {
                        "product_name": "Навушники AirPods Pro",
                        "quantity": 1,
                        "unit_price": 8500.00
                    },
                    {
                        "product_name": "Кабель Lightning",
                        "quantity": 3,
                        "unit_price": 350.00
                    },
                    {
                        "product_name": "Повербанк",
                        "quantity": 1,
                        "unit_price": 1200.00
                    }
                ]
            }
        ]
        
        created_count = 0
        
        for user_data in test_users:
            print(f"\n📝 Створення користувача: {user_data['name']}")
            
            result = await self.make_request(
                "POST", "/users",
                json=user_data,
                headers={"Content-Type": "application/json"}
            )
            
            if result["success"]:
                user = result["data"]["data"]
                self.created_users.append(user)
                created_count += 1
                
                print(f"✅ Користувача створено:")
                print(f"   ID: {user['id']}")
                print(f"   Ім'я: {user['name']}")
                print(f"   Email: {user['email']}")
                print(f"   Замовлень: {len(user['orders'])}")
                print(f"   Загальна вартість: ${user['total_orders_value']}")
                
                for i, order in enumerate(user['orders'], 1):
                    print(f"     Замовлення #{i}: {order['product_name']}")
                    print(f"       Кількість: {order['quantity']} x ${order['unit_price']} = ${order['total_price']}")
                    print(f"       Статус: {order['status']}")
            else:
                print(f"❌ Помилка створення: {result['data']}")
        
        print(f"\n🎉 Успішно створено {created_count} користувачів")
        return created_count > 0
    
    async def test_user_search(self):
        self.print_separator("ПОШУК КОРИСТУВАЧІВ")
        
        if not self.created_users:
            print("❌ Немає створених користувачів для тестування")
            return False
        
        test_email = self.created_users[0]['email']
        print(f"🔍 Пошук користувача за email: {test_email}")
        
        result = await self.make_request(
            "POST", "/users/search",
            json={"email": test_email},
            headers={"Content-Type": "application/json"}
        )
        
        if result["success"]:
            user = result["data"]["data"]
            print("✅ Користувача знайдено:")
            print(f"   Ім'я: {user['name']}")
            print(f"   Email: {user['email']}")
            print(f"   Замовлень: {len(user['orders'])}")
        else:
            print(f"❌ Помилка пошуку: {result['data']}")
            return False
        
        print(f"\n🔍 Пошук неіснуючого користувача...")
        result = await self.make_request(
            "POST", "/users/search",
            json={"email": "nonexistent@example.com"},
            headers={"Content-Type": "application/json"}
        )
        
        if result["status"] == 404:
            print("✅ Правильно обробляється відсутність користувача (404)")
        else:
            print(f"❌ Неправильна обробка: статус {result['status']}")
        
        return True
    
    async def test_get_all_users(self):
        self.print_separator("ОТРИМАННЯ ВСІХ КОРИСТУВАЧІВ")
        
        result = await self.make_request("GET", "/users")
        
        if result["success"]:
            users = result["data"]
            print(f"✅ Отримано {len(users)} користувачів:")
            
            for user in users:
                print(f"   👤 {user['name']} ({user['email']})")
                print(f"      Замовлень: {len(user['orders'])}, Вартість: ${user['total_orders_value']}")
        else:
            print(f"❌ Помилка отримання: {result['data']}")
            return False
        
        return True
    
    async def test_get_user_by_id(self):
        self.print_separator("ОТРИМАННЯ КОРИСТУВАЧА ЗА ID")
        
        if not self.created_users:
            print("❌ Немає користувачів для тестування")
            return False
        
        user_id = self.created_users[0]['id']
        print(f"🔍 Отримання користувача з ID: {user_id}")
        
        result = await self.make_request("GET", f"/users/{user_id}")
        
        if result["success"]:
            user = result["data"]
            print("✅ Користувача отримано:")
            print(f"   Ім'я: {user['name']}")
            print(f"   Email: {user['email']}")
            print(f"   Дата створення: {user['created_at'][:19].replace('T', ' ')}")
        else:
            print(f"❌ Помилка: {result['data']}")
            return False
        
        print(f"\n🔍 Тест з неіснуючим ID...")
        result = await self.make_request("GET", "/users/nonexistent-id")
        
        if result["status"] == 404:
            print("✅ Правильно обробляється неіснуючий ID (404)")
        else:
            print(f"❌ Неправильна обробка: {result['status']}")
        
        return True
    
    async def test_chat_messages(self):
        self.print_separator("API ПОВІДОМЛЕНЬ ЧАТУ")
        
        print("📋 Отримання повідомлень чату...")
        result = await self.make_request("GET", "/chat/messages")
        
        if result["success"]:
            messages = result["data"]
            print(f"✅ Отримано {len(messages)} повідомлень")
            for msg in messages[-3:]:
                timestamp = msg['timestamp'][:19].replace('T', ' ')
                print(f"   💬 [{timestamp}] {msg['user_name']}: {msg['message']}")
        else:
            print(f"❌ Помилка: {result['data']}")
            return False
        
        return True
    
    async def test_chat_stats(self):
        self.print_separator("СТАТИСТИКА ЧАТУ")
        
        result = await self.make_request("GET", "/chat/stats")
        
        if result["success"]:
            stats = result["data"]
            print("✅ Статистика отримана:")
            print(f"   Всього повідомлень: {stats['total_messages']}")
            print(f"   Активних з'єднань: {stats['active_connections']}")
            print(f"   Зареєстрованих користувачів: {stats['registered_users']}")
            
            print(f"\n   Повідомлення за типами:")
            for msg_type, count in stats['message_types'].items():
                print(f"     {msg_type}: {count}")
        else:
            print(f"❌ Помилка: {result['data']}")
            return False
        
        return True
    
    async def test_validation_errors(self):
        self.print_separator("ТЕСТУВАННЯ ВАЛІДАЦІЇ")
        
        print("🧪 Тестування помилок валідації:\n")
        
        print("1. Порожнє ім'я користувача:")
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "",
                "email": "test@example.com",
                "orders": []
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"   Статус: {result['status']} {'✅' if result['status'] == 422 else '❌'}")
        
        print("\n2. Неправильний email:")
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "Тест Користувач",
                "email": "invalid-email",
                "orders": []
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"   Статус: {result['status']} {'✅' if result['status'] == 422 else '❌'}")
        
        print("\n3. Порожня назва продукту:")
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "Тест Користувач",
                "email": "test2@example.com",
                "orders": [
                    {
                        "product_name": "",
                        "quantity": 1,
                        "unit_price": 100.00
                    }
                ]
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"   Статус: {result['status']} {'✅' if result['status'] == 422 else '❌'}")
        
        print("\n4. Негативна кількість:")
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "Тест Користувач",
                "email": "test3@example.com",
                "orders": [
                    {
                        "product_name": "Тестовий продукт",
                        "quantity": -1,
                        "unit_price": 100.00
                    }
                ]
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"   Статус: {result['status']} {'✅' if result['status'] == 422 else '❌'}")
        
        print("\n5. Негативна ціна:")
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "Тест Користувач",
                "email": "test4@example.com",
                "orders": [
                    {
                        "product_name": "Тестовий продукт",
                        "quantity": 1,
                        "unit_price": -50.00
                    }
                ]
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"   Статус: {result['status']} {'✅' if result['status'] == 422 else '❌'}")
        
        if self.created_users:
            print("\n6. Дублікат email:")
            result = await self.make_request(
                "POST", "/users",
                json={
                    "name": "Інший користувач",
                    "email": self.created_users[0]['email'],
                    "orders": []
                },
                headers={"Content-Type": "application/json"}
            )
            print(f"   Статус: {result['status']} {'✅' if result['status'] == 409 else '❌'}")
        
        return True
    
    async def test_performance(self):
        self.print_separator("ТЕСТУВАННЯ ПРОДУКТИВНОСТІ")
        
        print("⚡ Тестування швидкості відповіді API...")
        
        start_time = time.time()
        result = await self.make_request(
            "POST", "/users",
            json={
                "name": "Performance Test User",
                "email": f"perf_test_{int(time.time())}@example.com",
                "orders": [
                    {
                        "product_name": "Test Product",
                        "quantity": 1,
                        "unit_price": 100.00
                    }
                ]
            },
            headers={"Content-Type": "application/json"}
        )
        create_time = time.time() - start_time
        
        if result["success"]:
            print(f"✅ Створення користувача: {create_time:.3f}s")
        else:
            print(f"❌ Помилка створення користувача")
        
        start_time = time.time()
        result = await self.make_request("GET", "/users")
        get_all_time = time.time() - start_time
        
        if result["success"]:
            print(f"✅ Отримання всіх користувачів: {get_all_time:.3f}s")
        else:
            print(f"❌ Помилка отримання користувачів")
        
        if self.created_users:
            start_time = time.time()
            result = await self.make_request(
                "POST", "/users/search",
                json={"email": self.created_users[0]['email']},
                headers={"Content-Type": "application/json"}
            )
            search_time = time.time() - start_time
            
            if result["success"]:
                print(f"✅ Пошук користувача: {search_time:.3f}s")
            else:
                print(f"❌ Помилка пошуку")
        
        return True
    
    def print_summary(self):
        self.print_separator("ПІДСУМОК ТЕСТУВАННЯ")
        
        print(f"📊 Результати тестування:")
        print(f"   Створено користувачів: {len(self.created_users)}")
        
        if self.created_users:
            total_orders = sum(len(user['orders']) for user in self.created_users)
            total_value = sum(float(user['total_orders_value']) for user in self.created_users)
            
            print(f"   Всього замовлень: {total_orders}")
            print(f"   Загальна вартість: ${total_value:.2f}")
            
            print(f"\n👥 Створені користувачі:")
            for user in self.created_users:
                print(f"   • {user['name']} ({user['email']})")
                print(f"     Замовлень: {len(user['orders'])}, Вартість: ${user['total_orders_value']}")

async def run_comprehensive_tests():
    print("🚀 ПОЧАТОК КОМПЛЕКСНОГО ТЕСТУВАННЯ E-COMMERCE CHAT API")
    print("=" * 60)
    
    async with ECommerceAPITester() as tester:
        tests = [
            ("Головна сторінка", tester.test_root_endpoint),
            ("Створення користувачів", tester.test_create_user_with_orders),
            ("Пошук користувачів", tester.test_user_search),
            ("Отримання всіх користувачів", tester.test_get_all_users),
            ("Отримання за ID", tester.test_get_user_by_id),
            ("API чату", tester.test_chat_messages),
            ("Статистика чату", tester.test_chat_stats),
            ("Валідація даних", tester.test_validation_errors),
            ("Продуктивність", tester.test_performance)
        ]
        
        results = []
        
        for test_name, test_func in tests:
            try:
                print(f"\n🧪 Запуск тесту: {test_name}")
                result = await test_func()
                results.append((test_name, result))
                
                if result:
                    print(f"✅ Тест '{test_name}' пройдено")
                else:
                    print(f"❌ Тест '{test_name}' провалено")
                    
            except Exception as e:
                print(f"💥 Помилка в тесті '{test_name}': {e}")
                results.append((test_name, False))
        
        tester.print_summary()
        
        print(f"\n📈 ФІНАЛЬНІ РЕЗУЛЬТАТИ:")
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        print(f"   Пройдено: {passed}/{total} тестів")
        print(f"   Успішність: {(passed/total*100):.1f}%")
        
        if passed == total:
            print("🎉 ВСІ ТЕСТИ ПРОЙДЕНО УСПІШНО!")
        else:
            print("⚠️ Деякі тести провалено. Перевірте логи вище.")

def main():
    print("🎯 E-Commerce Chat API - Комплексне тестування")
    print("🔧 Переконайтеся, що сервер запущено: python ecommerce_chat_app.py")
    print()
    
    try:
        asyncio.run(run_comprehensive_tests())
    except KeyboardInterrupt:
        print("\n⚠️ Тестування перервано користувачем")
    except Exception as e:
        print(f"\n❌ Помилка під час тестування: {e}")

if __name__ == "__main__":
    main()
