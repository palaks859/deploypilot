import os
import time
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import FastAPI, Depends, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from prometheus_fastapi_instrumentator import Instrumentator

from app.db import Base, engine, get_db
from app.cache import redis_client
from app.models import Task, LoginRequest, TaskCreate, TaskUpdate, TaskResponse

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-prod")
AUTH_USER = os.getenv("APP_ADMIN_USER", "admin")
AUTH_PASS = os.getenv("APP_ADMIN_PASS", "changeme")

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TaskFlow API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://127.0.0.1:8080", "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Instrumentator().instrument(app).expose(app, endpoint="/metrics")

security = HTTPBearer()



def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        return payload.get("sub", "user")
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


@app.get("/health")
def health():
    return {"status": "ok", "service": "taskflow-api"}


@app.get("/slow")
def slow(delay_sec: float = 2.0):
    clamped = max(0.1, min(delay_sec, 10.0))
    time.sleep(clamped)
    return {"status": "completed", "slept_seconds": clamped}


@app.get("/crash")
def crash():
    raise RuntimeError("Simulated TaskFlow crash for failure/rollback demo")


@app.post("/auth/login")
def login(req: LoginRequest):
    if req.username != AUTH_USER or req.password != AUTH_PASS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    exp = datetime.now(timezone.utc) + timedelta(hours=8)
    token = jwt.encode({"sub": req.username, "exp": exp}, JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}


@app.get("/tasks", response_model=list[TaskResponse])
def list_tasks(_: str = Depends(get_current_user), db: Session = Depends(get_db)):
    if redis_client:
        cached = redis_client.get("tasks:all")
        if cached:
            import json
            return [TaskResponse(**item) for item in json.loads(cached)]
    tasks = db.query(Task).order_by(Task.id.asc()).all()
    if redis_client:
        import json
        redis_client.setex("tasks:all", 10, json.dumps([TaskResponse.model_validate(t).model_dump() for t in tasks]))
    return tasks


@app.post("/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, _: str = Depends(get_current_user), db: Session = Depends(get_db)):
    task = Task(title=payload.title.strip(), completed=False)
    db.add(task)
    db.commit()
    db.refresh(task)
    if redis_client:
        redis_client.delete("tasks:all")
    return task


@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, payload: TaskUpdate, _: str = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    task.completed = payload.completed
    db.commit()
    db.refresh(task)
    if redis_client:
        redis_client.delete("tasks:all")
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, _: str = Depends(get_current_user), db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    db.delete(task)
    db.commit()
    if redis_client:
        redis_client.delete("tasks:all")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
