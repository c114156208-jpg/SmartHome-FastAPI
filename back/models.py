from pydantic import BaseModel, Field
from typing import Optional, Dict

class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=30, description="設備名稱，例如：客廳智慧電視")
    device_type: str = Field(
        ...,
        description="設備類型：ac(冷氣)、light(電燈)、dehumidifier(除濕機)、tv(電視)、fan(電風扇)、air_purifier(空氣清淨機)"
    )
    room: str = Field(..., min_length=1, max_length=20, description="所在房間，例如：客廳、臥室、書房")
    setting_value: int = Field(default=26, ge=0, le=100, description="設定值(溫度/亮度%/音量%/風速%)")

class DeviceUpdate(BaseModel):
    is_on: Optional[bool] = Field(None, description="開關狀態")
    setting_value: Optional[int] = Field(None, ge=0, le=100, description="更新設定值(0~100)")

class DeviceResponse(BaseModel):
    id: int
    name: str
    device_type: str
    room: str
    is_on: bool
    setting_value: int
    power_watts: float
    hourly_cost_ntd: float

class SceneRequest(BaseModel):
    scene_name: str = Field(..., description="情境名稱：away(離家)、sleep(睡眠)、home(回家)")

class Config:
    from_attributes = True

class EnergySummaryResponse(BaseModel):
    total_devices: int
    active_devices: int
    total_power_watts: float
    power_limit_watts: float
    is_overload: bool
    warning_message: str
    room_breakdown: Dict[str, float]
    electricity_rate_ntd: float     
    estimated_hourly_cost: float    
    estimated_daily_cost: float     
    estimated_monthly_cost: float 

class Config:
        from_attributes = True