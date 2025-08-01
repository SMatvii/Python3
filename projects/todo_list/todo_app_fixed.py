from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum

app = FastAPI(
    title="To-Do List API",
    description="API для управління списком завдань",
    version="1.0.0"
)

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    priority: TaskPriority = Field(TaskPriority.MEDIUM)
    due_date: Optional[datetime] = Field(None)

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[TaskStatus] = Field(None)
    priority: Optional[TaskPriority] = Field(None)
    due_date: Optional[datetime] = Field(None)

class Task(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    updated_at: Optional[datetime]
    due_date: Optional[datetime]

class TaskStats(BaseModel):
    total_tasks: int
    todo_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    overdue_tasks: int

tasks_db: List[Task] = []
task_counter = 1

@app.get("/", tags=["Root"])
async def root():
    return {"message": "To-Do List API", "total_tasks": len(tasks_db)}

@app.post("/tasks", response_model=Task, tags=["Tasks"])
async def create_task(task: TaskCreate):
    global task_counter
    
    new_task = Task(
        id=task_counter,
        title=task.title,
        description=task.description,
        status=TaskStatus.TODO,
        priority=task.priority,
        created_at=datetime.now(),
        updated_at=None,
        due_date=task.due_date
    )
    
    tasks_db.append(new_task)
    task_counter += 1
    
    return new_task

@app.get("/tasks", response_model=List[Task], tags=["Tasks"])
async def get_tasks(
    status: Optional[TaskStatus] = None,
    priority: Optional[TaskPriority] = None,
    skip: int = 0,
    limit: int = 100
):
    filtered_tasks = tasks_db
    
    if status:
        filtered_tasks = [task for task in filtered_tasks if task.status == status]
    
    if priority:
        filtered_tasks = [task for task in filtered_tasks if task.priority == priority]
    
    return filtered_tasks[skip:skip + limit]

@app.get("/tasks/{task_id}", response_model=Task, tags=["Tasks"])
async def get_task(task_id: int):
    task = next((task for task in tasks_db if task.id == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    return task

@app.put("/tasks/{task_id}", response_model=Task, tags=["Tasks"])
async def update_task(task_id: int, task_update: TaskUpdate):
    task = next((task for task in tasks_db if task.id == task_id), None)
    if not task:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    
    if task_update.title is not None:
        task.title = task_update.title
    if task_update.description is not None:
        task.description = task_update.description
    if task_update.status is not None:
        task.status = task_update.status
    if task_update.priority is not None:
        task.priority = task_update.priority
    if task_update.due_date is not None:
        task.due_date = task_update.due_date
    
    task.updated_at = datetime.now()
    return task

@app.delete("/tasks/{task_id}", tags=["Tasks"])
async def delete_task(task_id: int):
    task_index = next((i for i, task in enumerate(tasks_db) if task.id == task_id), None)
    if task_index is None:
        raise HTTPException(status_code=404, detail="Завдання не знайдено")
    
    deleted_task = tasks_db.pop(task_index)
    return {"message": f"Завдання '{deleted_task.title}' видалено"}

@app.get("/tasks/stats/summary", response_model=TaskStats, tags=["Statistics"])
async def get_task_stats():
    total_tasks = len(tasks_db)
    todo_tasks = len([task for task in tasks_db if task.status == TaskStatus.TODO])
    in_progress_tasks = len([task for task in tasks_db if task.status == TaskStatus.IN_PROGRESS])
    completed_tasks = len([task for task in tasks_db if task.status == TaskStatus.DONE])
    
    now = datetime.now()
    overdue_tasks = len([
        task for task in tasks_db 
        if task.due_date and task.due_date < now and task.status != TaskStatus.DONE
    ])
    
    return TaskStats(
        total_tasks=total_tasks,
        todo_tasks=todo_tasks,
        in_progress_tasks=in_progress_tasks,
        completed_tasks=completed_tasks,
        overdue_tasks=overdue_tasks
    )

@app.post("/tasks/seed", tags=["Data"])
async def seed_tasks():
    global task_counter
    
    sample_tasks = [
        TaskCreate(title="Вивчити FastAPI", description="Прочитати документацію", priority=TaskPriority.HIGH),
        TaskCreate(title="Написати тести", description="Створити unit тести", priority=TaskPriority.MEDIUM),
        TaskCreate(title="Оптимізувати код", description="Покращити продуктивність", priority=TaskPriority.LOW)
    ]
    
    created_tasks = []
    for task_data in sample_tasks:
        new_task = Task(
            id=task_counter,
            title=task_data.title,
            description=task_data.description,
            status=TaskStatus.TODO,
            priority=task_data.priority,
            created_at=datetime.now(),
            updated_at=None,
            due_date=task_data.due_date
        )
        tasks_db.append(new_task)
        created_tasks.append(new_task)
        task_counter += 1
    
    return {"message": f"Створено {len(created_tasks)} тестових завдань", "tasks": created_tasks}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
