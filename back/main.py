import os
from fastapi.responses import HTMLResponse
import time
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional
import uvicorn

from database import Base, engine, SessionLocal, get_db
from models import DeviceCreate, DeviceUpdate, DeviceResponse, SceneRequest, EnergySummaryResponse
from service import SmartHomeService

app = FastAPI(
    title="智慧家居控制與能源監測系統 API",
    description="前後端分離版 - 後端純 RESTful API 服務",
    version="2.2.0"
)

service = SmartHomeService()

Base.metadata.create_all(bind=engine)
with SessionLocal() as db:
    service.seed_initial_data(db)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    print(
        f"[Middleware Log] {request.method} {request.url.path} | "
        f"Status: {response.status_code} | 處理時間: {process_time:.3f}s"
    )
    response.headers["X-Process-Time"] = f"{process_time:.3f}"
    return response


@app.get("/", response_class=HTMLResponse, tags=["前端介面"])
def serve_frontend():
    html_path = os.path.join(os.path.dirname(__file__), "..", "front", "index.html")
    with open(html_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/devices", response_model=List[DeviceResponse], tags=["設備管理"])
def list_devices(room: Optional[str] = None, sort_by_power: bool = False, db: Session = Depends(get_db)):
    return service.get_all_devices(db=db, room=room, sort_by_power=sort_by_power)

@app.get("/api/devices/{device_id}", response_model=DeviceResponse, tags=["設備管理"])
def get_device(device_id: int, db: Session = Depends(get_db)):
    device = service.get_device_by_id(db=db, device_id=device_id)
    if not device:
        raise HTTPException(status_code=404, detail="找不到該設備")
    return device

@app.post("/api/devices", response_model=DeviceResponse, status_code=201, tags=["設備管理"])
def create_device(device: DeviceCreate, db: Session = Depends(get_db)):
    try:
        return service.add_device(db=db, payload=device)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/devices/{device_id}", response_model=DeviceResponse, tags=["設備管理"])
def update_device(device_id: int, payload: DeviceUpdate, db: Session = Depends(get_db)):
    updated = service.update_device(db=db, device_id=device_id, payload=payload)
    if not updated:
        raise HTTPException(status_code=404, detail="找不到該設備")
    return updated

@app.delete("/api/devices/{device_id}", tags=["設備管理"])
def delete_device(device_id: int, db: Session = Depends(get_db)):
    if not service.delete_device(db=db, device_id=device_id):
        raise HTTPException(status_code=404, detail="找不到該設備")
    return {"message": f"設備 ID {device_id} 已成功移除"}

@app.post("/api/scenes", tags=["智慧情境控制"])
def trigger_scene(payload: SceneRequest, db: Session = Depends(get_db)):
    try:
        msg = service.activate_scene(db=db, scene_name=payload.scene_name)
        return {"message": msg}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/summary", response_model=EnergySummaryResponse, tags=["能源分析"])
def energy_summary(db: Session = Depends(get_db)):
    return service.get_energy_summary(db=db)

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)