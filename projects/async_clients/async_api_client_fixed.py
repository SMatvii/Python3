import aiohttp
import asyncio
import json
from typing import List, Dict, Optional
from dataclasses import dataclass

@dataclass
class User:
    id: int
    name: str
    username: str
    email: str
    phone: str
    website: str
    company_name: str
    address_city: str
    address_zipcode: str

class JSONPlaceholderClient:
    def __init__(self, base_url: str = "https://jsonplaceholder.typicode.com"):
        self.base_url = base_url
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                'User-Agent': 'AsyncPythonClient/1.0',
                'Accept': 'application/json'
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def get_all_users(self) -> List[User]:
        try:
            async with self.session.get(f"{self.base_url}/users") as response:
                if response.status == 200:
                    data = await response.json()
                    users = []
                    
                    for user_data in data:
                        user = User(
                            id=user_data['id'],
                            name=user_data['name'],
                            username=user_data['username'],
                            email=user_data['email'],
                            phone=user_data['phone'],
                            website=user_data['website'],
                            company_name=user_data['company']['name'],
                            address_city=user_data['address']['city'],
                            address_zipcode=user_data['address']['zipcode']
                        )
                        users.append(user)
                    
                    return users
                else:
                    return []
        except Exception as e:
            print(f"Помилка отримання користувачів: {e}")
            return []
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        try:
            async with self.session.get(f"{self.base_url}/users/{user_id}") as response:
                if response.status == 200:
                    user_data = await response.json()
                    return User(
                        id=user_data['id'],
                        name=user_data['name'],
                        username=user_data['username'],
                        email=user_data['email'],
                        phone=user_data['phone'],
                        website=user_data['website'],
                        company_name=user_data['company']['name'],
                        address_city=user_data['address']['city'],
                        address_zipcode=user_data['address']['zipcode']
                    )
                return None
        except Exception as e:
            print(f"Помилка отримання користувача {user_id}: {e}")
            return None
    
    async def get_posts_by_user(self, user_id: int) -> List[Dict]:
        try:
            async with self.session.get(f"{self.base_url}/posts?userId={user_id}") as response:
                if response.status == 200:
                    return await response.json()
                return []
        except Exception as e:
            print(f"Помилка отримання постів користувача {user_id}: {e}")
            return []

async def demo_usage():
    async with JSONPlaceholderClient() as client:
        users = await client.get_all_users()
        print(f"Отримано {len(users)} користувачів")
        
        if users:
            first_user = users[0]
            print(f"Перший користувач: {first_user.name} ({first_user.email})")
            
            posts = await client.get_posts_by_user(first_user.id)
            print(f"У користувача {first_user.name} є {len(posts)} постів")

if __name__ == "__main__":
    asyncio.run(demo_usage())
