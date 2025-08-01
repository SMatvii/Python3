import asyncio
import aiohttp
import aiomysql
import logging
from typing import List, Dict, Optional
from datetime import datetime
import json

from async_api_client import JSONPlaceholderClient, User
from async_mysql_client import AsyncMySQLClient, DatabaseUser, DATABASE_CONFIG


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AsyncDataSynchronizer:
    def __init__(self, db_config: Dict = DATABASE_CONFIG):
        self.db_config = db_config
        self.api_client: Optional[JSONPlaceholderClient] = None
        self.db_client: Optional[AsyncMySQLClient] = None
    
    async def __aenter__(self):
        self.api_client = JSONPlaceholderClient()
        await self.api_client.__aenter__()
        
        self.db_client = AsyncMySQLClient(**self.db_config)
        await self.db_client.__aenter__()
        await self.db_client.create_users_table()
        
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.api_client:
            await self.api_client.__aexit__(exc_type, exc_val, exc_tb)
        if self.db_client:
            await self.db_client.__aexit__(exc_type, exc_val, exc_tb)
    
    def convert_api_user_to_db_user(self, api_user: User) -> DatabaseUser:
        return DatabaseUser(
            name=api_user.name,
            username=f"{api_user.username}_api",
            email=api_user.email,
            phone=api_user.phone,
            website=api_user.website,
            company_name=api_user.company_name,
            address_city=api_user.address_city,
            address_zipcode=api_user.address_zipcode
        )
    
    async def sync_users_from_api_to_db(self) -> int:
        logger.info("🔄 Початок синхронізації користувачів з API до БД...")
        api_users = await self.api_client.get_all_users()
        if not api_users:
            logger.warning("⚠️ Не вдалося отримати користувачів з API")
            return 0
        
        existing_users = await self.db_client.get_all_users()
        existing_emails = {user.email for user in existing_users}
        
        added_count = 0
        for api_user in api_users:
            if api_user.email not in existing_emails:
                db_user = self.convert_api_user_to_db_user(api_user)
                user_id = await self.db_client.add_user(db_user)
                
                if user_id:
                    added_count += 1
                    logger.info(f"➕ Додано користувача: {api_user.name}")
                else:
                    logger.error(f"❌ Не вдалося додати користувача: {api_user.name}")
            else:
                logger.info(f"⏭️ Користувач вже існує: {api_user.name}")
        
        logger.info(f"✅ Синхронізація завершена. Додано {added_count} нових користувачів")
        return added_count
    
    async def create_user_locally(self, name: str, email: str, username: str = None, 
                                phone: str = "", website: str = "", 
                                company_name: str = "", city: str = "", 
                                zipcode: str = "") -> Optional[int]:
        if not username:
            username = email.split('@')[0]
        
        user = DatabaseUser(
            name=name,
            username=username,
            email=email,
            phone=phone,
            website=website,
            company_name=company_name,
            address_city=city,
            address_zipcode=zipcode
        )
        
        user_id = await self.db_client.add_user(user)
        if user_id:
            logger.info(f"✅ Локально створено користувача: {name} (ID: {user_id})")
        else:
            logger.error(f"❌ Не вдалося створити користувача: {name}")
        
        return user_id
    
    async def delete_user_by_id(self, user_id: int) -> bool:
        user = await self.db_client.get_user_by_id(user_id)
        if not user:
            logger.warning(f"⚠️ Користувача з ID {user_id} не знайдено")
            return False
        
        success = await self.db_client.delete_user(user_id)
        if success:
            logger.info(f"🗑️ Видалено користувача: {user.name} (ID: {user_id})")
        else:
            logger.error(f"❌ Не вдалося видалити користувача з ID: {user_id}")
        
        return success
    
    async def delete_user_by_email(self, email: str) -> bool:
        users = await self.db_client.search_users_by_email(email)
        
        if not users:
            logger.warning(f"⚠️ Користувача з email {email} не знайдено")
            return False
        
        user_to_delete = users[0]
        success = await self.db_client.delete_user(user_to_delete.id)
        
        if success:
            logger.info(f"🗑️ Видалено користувача: {user_to_delete.name} ({email})")
        else:
            logger.error(f"❌ Не вдалося видалити користувача з email: {email}")
        
        return success
    
    async def get_all_users_info(self) -> Dict:
        db_users = await self.db_client.get_all_users()
        users_count = await self.db_client.get_users_count()
        
        return {
            "total_users": users_count,
            "users": [
                {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "username": user.username,
                    "city": user.address_city,
                    "company": user.company_name,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "updated_at": user.updated_at.isoformat() if user.updated_at else None
                }
                for user in db_users
            ]
        }
    
    async def compare_api_and_db_users(self) -> Dict:
        logger.info("🔍 Порівняння користувачів з API та БД...")
        
        api_users = await self.api_client.get_all_users()
        db_users = await self.db_client.get_all_users()
        
        api_emails = {user.email for user in api_users}
        db_emails = {user.email for user in db_users}
        
        only_in_api = api_emails - db_emails
        only_in_db = db_emails - api_emails
        in_both = api_emails & db_emails
        
        comparison = {
            "api_users_count": len(api_users),
            "db_users_count": len(db_users),
            "only_in_api": list(only_in_api),
            "only_in_db": list(only_in_db),
            "in_both": list(in_both),
            "sync_needed": len(only_in_api) > 0
        }
        
        logger.info(f"📊 API: {len(api_users)}, БД: {len(db_users)}, "
                   f"Спільних: {len(in_both)}, Потрібна синхронізація: {comparison['sync_needed']}")
        
        return comparison

async def demo_async_synchronizer():
    print("🔄 Демонстрація асинхронного синхронізатора даних")
    print("=" * 70)
    
    try:
        async with AsyncDataSynchronizer() as sync:
            print("\n1. Порівняння користувачів з API та БД...")
            comparison = await sync.compare_api_and_db_users()
            print(f"   📊 API користувачів: {comparison['api_users_count']}")
            print(f"   📊 БД користувачів: {comparison['db_users_count']}")
            print(f"   📊 Спільних: {len(comparison['in_both'])}")
            print(f"   📊 Тільки в API: {len(comparison['only_in_api'])}")
            print(f"   📊 Тільки в БД: {len(comparison['only_in_db'])}")
            
            if comparison['sync_needed']:
                print("\n2. Синхронізація користувачів з API...")
                added = await sync.sync_users_from_api_to_db()
                print(f"   ✅ Додано {added} нових користувачів")
            else:
                print("\n2. Синхронізація не потрібна - всі користувачі вже в БД")
            
            print("\n3. Створення локального користувача...")
            user_id = await sync.create_user_locally(
                name="Асинхронний Тестер",
                email="async.tester@example.com",
                username="async_tester",
                phone="+380987654321",
                company_name="AsyncTech",
                city="Львів",
                zipcode="79000"
            )
            
            if user_id:
                print(f"   ✅ Створено користувача з ID: {user_id}")
            
            print("\n4. Отримання інформації про всіх користувачів...")
            info = await sync.get_all_users_info()
            print(f"   📊 Загальна кількість: {info['total_users']}")
            
            for user in info['users'][-3:]:
                print(f" 👤 {user['name']} ({user['email']}) - {user['city']}")
            
            print("\n5. Видалення тестового користувача...")
            deleted = await sync.delete_user_by_email("async.tester@example.com")
            if deleted:
                print("   🗑️ Тестового користувача видалено")
            
            print("\n6. Фінальна статистика...")
            final_info = await sync.get_all_users_info()
            print(f"   📊 Залишилось користувачів: {final_info['total_users']}")
    
    except Exception as e:
        print(f"   ❌ Критична помилка: {e}")
        logger.exception("Детальна інформація про помилку:")
    
    print("\n" + "=" * 70)
    print("🎉 Демонстрація завершена!")

async def interactive_demo():
    print("🎮 Інтерактивна демонстрація асинхронного клієнта")
    print("=" * 60)
    
    commands = {
        "1": "Синхронізувати користувачів з API",
        "2": "Показати всіх користувачів",
        "3": "Створити нового користувача",
        "4": "Видалити користувача за ID",
        "5": "Пошук користувачів за email",
        "6": "Порівняти API та БД",
        "0": "Вийти"
    }
    
    try:
        async with AsyncDataSynchronizer() as sync:
            while True:
                print("\n📋 Доступні команди:")
                for cmd, desc in commands.items():
                    print(f"   {cmd}. {desc}")
                
                choice = input("\n➤ Оберіть команду (0-6): ").strip()
                
                if choice == "0":
                    print("👋 До побачення!")
                    break
                elif choice == "1":
                    print("🔄 Синхронізація...")
                    added = await sync.sync_users_from_api_to_db()
                    print(f"✅ Додано {added} користувачів")
                elif choice == "2":
                    info = await sync.get_all_users_info()
                    print(f"👥 Користувачів у БД: {info['total_users']}")
                    for user in info['users']:
                        print(f"   {user['id']}. {user['name']} ({user['email']})")
                elif choice == "3":
                    name = input("   Ім'я: ")
                    email = input("   Email: ")
                    user_id = await sync.create_user_locally(name, email)
                    if user_id:
                        print(f"✅ Створено користувача з ID: {user_id}")
                elif choice == "4":
                    try:
                        user_id = int(input("   ID користувача для видалення: "))
                        deleted = await sync.delete_user_by_id(user_id)
                        if deleted:
                            print("✅ Користувача видалено")
                    except ValueError:
                        print("❌ Невірний ID")
                elif choice == "5":
                    pattern = input("   Шаблон email для пошуку: ")
                    users = await sync.db_client.search_users_by_email(pattern)
                    print(f"🔍 Знайдено {len(users)} користувачів:")
                    for user in users:
                        print(f"   {user.id}. {user.name} ({user.email})")
                elif choice == "6":
                    comparison = await sync.compare_api_and_db_users()
                    print("📊 Статистика порівняння:")
                    print(f"   API: {comparison['api_users_count']}")
                    print(f"   БД: {comparison['db_users_count']}")
                    print(f"   Потрібна синхронізація: {comparison['sync_needed']}")
                else:
                    print("❌ Невірна команда")
    
    except Exception as e:
        print(f"❌ Помилка: {e}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        asyncio.run(interactive_demo())
    else:
        asyncio.run(demo_async_synchronizer())
