from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List

app = FastAPI(title="User Names API", description="API для управління іменами користувачів")
users_names: List[str] = []

class UserName(BaseModel):
    name: str

class Message(BaseModel):
    message: str

@app.get("/")
async def root():
    return {"message": "Ласкаво просимо до API управління іменами користувачів!"}

@app.post("/users", response_model=Message)
async def add_user_name(user: UserName):
    if not user.name.strip():
        raise HTTPException(status_code=400, detail="Ім'я не може бути порожнім")
    
    if user.name.lower() in [name.lower() for name in users_names]:
        raise HTTPException(status_code=409, detail=f"Ім'я '{user.name}' вже існує")
    
    users_names.append(user.name)
    return Message(message=f"Ім'я '{user.name}' успішно додано")

@app.get("/users", response_model=List[str])
async def get_all_users():
    return users_names

@app.delete("/users/{name}", response_model=Message)
async def delete_user_name(name: str):
    if not name.strip():
        raise HTTPException(status_code=400, detail="Ім'я не може бути порожнім")
    
    name_to_delete = None
    for user_name in users_names:
        if user_name.lower() == name.lower():
            name_to_delete = user_name
            break
    
    if name_to_delete is None:
        raise HTTPException(status_code=404, detail=f"Ім'я '{name}' не знайдено")
    
    users_names.remove(name_to_delete)
    return Message(message=f"Ім'я '{name_to_delete}' успішно видалено")

@app.get("/users/count")
async def get_users_count():
    return {"count": len(users_names)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
