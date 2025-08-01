import aiomysql
import asyncio
import logging
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import json


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DatabaseUser:
    id: Optional[int] = None
    name: str = ""
    username: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    company_name: str = ""
    address_city: str = ""
    address_zipcode: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class AsyncMySQLClient:
    def __init__(self, host: str = "localhost", port: int = 3306, 
                 user: str = "root", password: str = "", database: str = "fastapi_users"):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.pool: Optional[aiomysql.Pool] = None
    
    async def create_connection_pool(self):
        try:
            self.pool = await aiomysql.create_pool(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                db=self.database,
                charset='utf8mb4',
                autocommit=True,
                maxsize=10,
                minsize=1
            )
            logger.info("✅ Пул з'єднань з MySQL створено успішно")
        except Exception as e:
            logger.error(f"❌ Помилка створення пулу з'єднань: {e}")
            raise
    
    async def close_pool(self):
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()
            logger.info("🔐 Пул з'єднань закрито")
    
    async def __aenter__(self):
        await self.create_connection_pool()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close_pool()
    
    async def create_users_table(self):
        create_table_query = """
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            username VARCHAR(100) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            phone VARCHAR(50),
            website VARCHAR(255),
            company_name VARCHAR(255),
            address_city VARCHAR(100),
            address_zipcode VARCHAR(20),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_email (email),
            INDEX idx_username (username)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(create_table_query)
                    logger.info("✅ Таблиця користувачів створена/перевірена")
        except Exception as e:
            logger.error(f"❌ Помилка створення таблиці: {e}")
            raise
    
    async def get_all_users(self) -> List[DatabaseUser]:
        query = """
        SELECT id, name, username, email, phone, website, 
               company_name, address_city, address_zipcode, 
               created_at, updated_at 
        FROM users 
        ORDER BY created_at DESC
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cursor:
                    await cursor.execute(query)
                    rows = await cursor.fetchall()
                    
                    users = []
                    for row in rows:
                        user = DatabaseUser(
                            id=row['id'],
                            name=row['name'],
                            username=row['username'],
                            email=row['email'],
                            phone=row['phone'] or "",
                            website=row['website'] or "",
                            company_name=row['company_name'] or "",
                            address_city=row['address_city'] or "",
                            address_zipcode=row['address_zipcode'] or "",
                            created_at=row['created_at'],
                            updated_at=row['updated_at']
                        )
                        users.append(user)
                    
                    logger.info(f"✅ Отримано {len(users)} користувачів з бази даних")
                    return users
        
        except Exception as e:
            logger.error(f"❌ Помилка отримання користувачів: {e}")
            return []
    
    async def get_user_by_id(self, user_id: int) -> Optional[DatabaseUser]:
        query = """
        SELECT id, name, username, email, phone, website, 
               company_name, address_city, address_zipcode, 
               created_at, updated_at 
        FROM users 
        WHERE id = %s
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cursor:
                    await cursor.execute(query, (user_id,))
                    row = await cursor.fetchone()
                    
                    if row:
                        user = DatabaseUser(
                            id=row['id'],
                            name=row['name'],
                            username=row['username'],
                            email=row['email'],
                            phone=row['phone'] or "",
                            website=row['website'] or "",
                            company_name=row['company_name'] or "",
                            address_city=row['address_city'] or "",
                            address_zipcode=row['address_zipcode'] or "",
                            created_at=row['created_at'],
                            updated_at=row['updated_at']
                        )
                        logger.info(f"✅ Знайдено користувача: {user.name}")
                        return user
                    else:
                        logger.warning(f"⚠️ Користувача з ID {user_id} не знайдено")
                        return None
        
        except Exception as e:
            logger.error(f"❌ Помилка отримання користувача: {e}")
            return None
    
    async def add_user(self, user: DatabaseUser) -> Optional[int]:
        query = """
        INSERT INTO users (name, username, email, phone, website, 
                          company_name, address_city, address_zipcode)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (
                        user.name,
                        user.username,
                        user.email,
                        user.phone,
                        user.website,
                        user.company_name,
                        user.address_city,
                        user.address_zipcode
                    ))
                    
                    user_id = cursor.lastrowid
                    logger.info(f"✅ Додано користувача: {user.name} (ID: {user_id})")
                    return user_id
        
        except aiomysql.IntegrityError as e:
            if "Duplicate entry" in str(e):
                logger.error(f"❌ Користувач з таким email або username вже існує: {e}")
            else:
                logger.error(f"❌ Помилка цілісності даних: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Помилка додавання користувача: {e}")
            return None
    
    async def update_user(self, user_id: int, user: DatabaseUser) -> bool:
        query = """
        UPDATE users 
        SET name = %s, username = %s, email = %s, phone = %s, 
            website = %s, company_name = %s, address_city = %s, 
            address_zipcode = %s
        WHERE id = %s
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (
                        user.name,
                        user.username,
                        user.email,
                        user.phone,
                        user.website,
                        user.company_name,
                        user.address_city,
                        user.address_zipcode,
                        user_id
                    ))
                    
                    if cursor.rowcount > 0:
                        logger.info(f"✅ Оновлено користувача з ID: {user_id}")
                        return True
                    else:
                        logger.warning(f"⚠️ Користувача з ID {user_id} не знайдено для оновлення")
                        return False
        
        except Exception as e:
            logger.error(f"❌ Помилка оновлення користувача: {e}")
            return False
    
    async def delete_user(self, user_id: int) -> bool:
        query = "DELETE FROM users WHERE id = %s"
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor() as cursor:
                    await cursor.execute(query, (user_id,))
                    
                    if cursor.rowcount > 0:
                        logger.info(f"✅ Видалено користувача з ID: {user_id}")
                        return True
                    else:
                        logger.warning(f"⚠️ Користувача з ID {user_id} не знайдено для видалення")
                        return False
        
        except Exception as e:
            logger.error(f"❌ Помилка видалення користувача: {e}")
            return False
    
    async def search_users_by_email(self, email_pattern: str) -> List[DatabaseUser]:
        query = """
        SELECT id, name, username, email, phone, website, 
               company_name, address_city, address_zipcode, 
               created_at, updated_at 
        FROM users 
        WHERE email LIKE %s
        ORDER BY name
        """
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cursor:
                    await cursor.execute(query, (f"%{email_pattern}%",))
                    rows = await cursor.fetchall()
                    
                    users = []
                    for row in rows:
                        user = DatabaseUser(
                            id=row['id'],
                            name=row['name'],
                            username=row['username'],
                            email=row['email'],
                            phone=row['phone'] or "",
                            website=row['website'] or "",
                            company_name=row['company_name'] or "",
                            address_city=row['address_city'] or "",
                            address_zipcode=row['address_zipcode'] or "",
                            created_at=row['created_at'],
                            updated_at=row['updated_at']
                        )
                        users.append(user)
                    
                    logger.info(f"✅ Знайдено {len(users)} користувачів за шаблоном: {email_pattern}")
                    return users
        
        except Exception as e:
            logger.error(f"❌ Помилка пошуку користувачів: {e}")
            return []
    
    async def get_users_count(self) -> int:
        query = "SELECT COUNT(*) as count FROM users"
        
        try:
            async with self.pool.acquire() as conn:
                async with conn.cursor(aiomysql.DictCursor) as cursor:
                    await cursor.execute(query)
                    result = await cursor.fetchone()
                    count = result['count'] if result else 0
                    logger.info(f"✅ У базі даних {count} користувачів")
                    return count
        
        except Exception as e:
            logger.error(f"❌ Помилка підрахунку користувачів: {e}")
            return 0

DATABASE_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "fastapi_users"
}

async def demo_mysql_client():
    print("🗄️ Демонстрація асинхронного MySQL клієнта")
    print("=" * 60)
    print("⚠️ Увага: Для роботи потрібна налаштована MySQL база даних")
    
    try:
        async with AsyncMySQLClient(**DATABASE_CONFIG) as db:
            print("\n1. Створення таблиці користувачів...")
            await db.create_users_table()
            
            print("\n2. Додавання тестового користувача...")
            test_user = DatabaseUser(
                name="Тестовий Користувач",
                username="test_user_async",
                email="test_async@example.com",
                phone="+380123456789",
                website="https://test.com",
                company_name="Тестова компанія",
                address_city="Київ",
                address_zipcode="01001"
            )
            
            user_id = await db.add_user(test_user)
            if user_id:
                print(f"   ✅ Користувача додано з ID: {user_id}")
            
            print("\n3. Отримання всіх користувачів...")
            users = await db.get_all_users()
            print(f"   ✅ Знайдено {len(users)} користувачів")
            
            for user in users[-3:]:
                print(f"   👤 {user.name} ({user.email}) - {user.address_city}")
            
            print("\n4. Пошук користувачів за email...")
            found_users = await db.search_users_by_email("test")
            print(f"   ✅ Знайдено {len(found_users)} користувачів з 'test' в email")
            
            print("\n5. Підрахунок користувачів...")
            count = await db.get_users_count()
            print(f"   ✅ Загальна кількість: {count} користувачів")
            
    except Exception as e:
        print(f"   ❌ Помилка підключення до бази даних: {e}")
        print("   💡 Переконайтеся, що MySQL запущений та налаштований правильно")
    
    print("\n" + "=" * 60)
    print("🎉 Демонстрація завершена!")

if __name__ == "__main__":
    asyncio.run(demo_mysql_client())
