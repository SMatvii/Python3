from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import json
import os
from datetime import datetime


app = FastAPI(title="Persistent User Names API", description="API з збереженням даних у файл")

DATA_FILE = "users_data.json"

class UserName(BaseModel):
    name: str

class Message(BaseModel):
    message: str

class UserRecord(BaseModel):
    name: str
    added_at: str
    id: int

def load_users() -> List[UserRecord]:
    if not os.path.exists(DATA_FILE):
        return []
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return [UserRecord(**user) for user in data]
    except (json.JSONDecodeError, KeyError):
        return []

def save_users(users: List[UserRecord]):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump([user.dict() for user in users], f, ensure_ascii=False, indent=2)

def get_next_id(users: List[UserRecord]) -> int:
    if not users:
        return 1
    return max(user.id for user in users) + 1

users_list = load_users()

@app.get("/")
async def root():
    return {
        "message": "API з збереженням даних у файл",
        "data_file": DATA_FILE,
        "users_count": len(users_list)
    }

@app.post("/users", response_model=Message)
async def add_user_name(user: UserName):
    global users_list
    
    if not user.name.strip():
        raise HTTPException(status_code=400, detail="Ім'я не може бути порожнім")
    if any(u.name.lower() == user.name.lower() for u in users_list):
        raise HTTPException(status_code=409, detail=f"Ім'я '{user.name}' вже існує")
    
    new_user = UserRecord(
        name=user.name,
        added_at=datetime.now().isoformat(),
        id=get_next_id(users_list)
    )
    
    users_list.append(new_user)
    save_users(users_list)
    
    return Message(message=f"Ім'я '{user.name}' успішно додано і збережено")

@app.get("/users", response_model=List[UserRecord])
async def get_all_users():
    return users_list

@app.get("/users/simple", response_model=List[str])
async def get_simple_users_list():
    return [user.name for user in users_list]

@app.delete("/users/{name}", response_model=Message)
async def delete_user_name(name: str):
    global users_list
    
    if not name.strip():
        raise HTTPException(status_code=400, detail="Ім'я не може бути порожнім")
    
    user_to_delete = None
    for user in users_list:
        if user.name.lower() == name.lower():
            user_to_delete = user
            break
    
    if not user_to_delete:
        raise HTTPException(status_code=404, detail=f"Ім'я '{name}' не знайдено")
    
    users_list.remove(user_to_delete)
    save_users(users_list)
    
    return Message(message=f"Ім'я '{user_to_delete.name}' успішно видалено")

@app.delete("/users/id/{user_id}", response_model=Message)
async def delete_user_by_id(user_id: int):
    global users_list
    
    user_to_delete = None
    for user in users_list:
        if user.id == user_id:
            user_to_delete = user
            break
    
    if not user_to_delete:
        raise HTTPException(status_code=404, detail=f"Користувача з ID {user_id} не знайдено")
    
    users_list.remove(user_to_delete)
    save_users(users_list)
    
    return Message(message=f"Користувача '{user_to_delete.name}' (ID: {user_id}) успішно видалено")

@app.get("/users/stats")
async def get_users_stats():
    if not users_list:
        return {
            "total_users": 0,
            "oldest_user": None,
            "newest_user": None,
            "file_exists": os.path.exists(DATA_FILE)
        }
    
    sorted_users = sorted(users_list, key=lambda x: x.added_at)
    
    return {
        "total_users": len(users_list),
        "oldest_user": {
            "name": sorted_users[0].name,
            "added_at": sorted_users[0].added_at,
            "id": sorted_users[0].id
        },
        "newest_user": {
            "name": sorted_users[-1].name,
            "added_at": sorted_users[-1].added_at,
            "id": sorted_users[-1].id
        },
        "file_exists": os.path.exists(DATA_FILE),
        "file_size_bytes": os.path.getsize(DATA_FILE) if os.path.exists(DATA_FILE) else 0
    }

@app.post("/users/backup")
async def create_backup():
    if not os.path.exists(DATA_FILE):
        raise HTTPException(status_code=404, detail="Файл даних не існує")
    
    backup_filename = f"backup_users_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(DATA_FILE, 'r', encoding='utf-8') as source:
        with open(backup_filename, 'w', encoding='utf-8') as backup:
            backup.write(source.read())
    
    return {
        "message": "Резервну копію створено",
        "backup_file": backup_filename,
        "users_count": len(users_list)
    }

@app.delete("/users/clear-all", response_model=Message)
async def clear_all_users():
    global users_list
    
    users_count = len(users_list)
    users_list.clear()
    save_users(users_list)
    
    return Message(message=f"Всіх користувачів ({users_count}) успішно видалено")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
