from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from models import DeviceCreate, DeviceUpdate
from patterns import DeviceFactory, SceneContext
from database import DeviceDB

POWER_LIMIT_WATTS = 10000.0  
ELECTRICITY_RATE_NTD = 3.5  


class SmartHomeService:
    def seed_initial_data(self, db: Session):
        """若資料表為空，自動寫入原本 devices.json 的 5 筆預設設備"""
        existing = db.execute(select(DeviceDB)).scalars().first()
        if existing:
            return

        initial_data = [
            DeviceDB(name="客廳變頻冷氣", device_type="ac", room="客廳", is_on=False, setting_value=25),
            DeviceDB(name="客廳主吊燈", device_type="light", room="客廳", is_on=False, setting_value=80),
            DeviceDB(name="臥室分離式冷氣", device_type="ac", room="臥室", is_on=True, setting_value=27),
            DeviceDB(name="書房除濕機", device_type="dehumidifier", room="書房", is_on=False, setting_value=50),
            DeviceDB(name="妹妹冷氣", device_type="ac", room="妹妹房間", is_on=False, setting_value=27),
        ]
        db.add_all(initial_data)
        db.commit()

    def _enrich_with_power(self, item: DeviceDB) -> dict:
        """將 SQLAlchemy ORM 物件轉成 dict 並計算即時耗電量與每小時電費"""
        device_obj = DeviceFactory.create_device(
            item.device_type, item.name, item.setting_value, item.is_on
        )
        watts = device_obj.calculate_power()
        hourly_cost = round((watts / 1000.0) * ELECTRICITY_RATE_NTD, 2) 
        return {
            "id": item.id,
            "name": item.name,
            "device_type": item.device_type,
            "room": item.room,
            "is_on": item.is_on,
            "setting_value": item.setting_value,
            "power_watts": watts,
            "hourly_cost_ntd": hourly_cost, 
        }

    def get_all_devices(
        self, db: Session, room: Optional[str] = None, sort_by_power: bool = False
    ) -> List[dict]:
        stmt = select(DeviceDB)
        if room:
            stmt = stmt.where(DeviceDB.room == room)
        db_devices = db.execute(stmt).scalars().all()

        enriched = [self._enrich_with_power(d) for d in db_devices]
        if sort_by_power:
            enriched.sort(key=lambda x: x["power_watts"], reverse=True)
        return enriched

    def get_device_by_id(self, db: Session, device_id: int) -> Optional[dict]:
        device = db.execute(
            select(DeviceDB).where(DeviceDB.id == device_id)
        ).scalars().first()
        return self._enrich_with_power(device) if device else None

    def add_device(self, db: Session, payload: DeviceCreate) -> dict:
        DeviceFactory.create_device(payload.device_type, payload.name, payload.setting_value, True)

        new_device = DeviceDB(
            name=payload.name,
            device_type=payload.device_type.lower(),
            room=payload.room,
            is_on=True,
            setting_value=payload.setting_value,
        )
        db.add(new_device)
        db.commit()
        db.refresh(new_device)
        return self._enrich_with_power(new_device)

    def update_device(self, db: Session, device_id: int, payload: DeviceUpdate) -> Optional[dict]:
        device = db.execute(
            select(DeviceDB).where(DeviceDB.id == device_id)
        ).scalars().first()
        if not device:
            return None

        if payload.is_on is not None:
            device.is_on = payload.is_on
        if payload.setting_value is not None:
            device.setting_value = payload.setting_value

        db.commit()
        db.refresh(device)
        return self._enrich_with_power(device)

    def delete_device(self, db: Session, device_id: int) -> bool:
        device = db.execute(
            select(DeviceDB).where(DeviceDB.id == device_id)
        ).scalars().first()
        if not device:
            return False

        db.delete(device)
        db.commit()
        return True

    def activate_scene(self, db: Session, scene_name: str) -> str:
        """透過 Strategy 模式批次更新所有設備狀態並寫回 SQLite"""
        db_devices = db.execute(select(DeviceDB)).scalars().all()

        dict_devices = [
            {
                "id": d.id,
                "name": d.name,
                "device_type": d.device_type,
                "room": d.room,
                "is_on": d.is_on,
                "setting_value": d.setting_value,
            }
            for d in db_devices
        ]
        message = SceneContext.execute_scene(scene_name, dict_devices)

        state_map = {item["id"]: item for item in dict_devices}
        for d in db_devices:
            updated = state_map[d.id]
            d.is_on = updated["is_on"]
            d.setting_value = updated["setting_value"]
        db.commit()
        return message

    def get_energy_summary(self, db: Session) -> dict:
        all_devices = self.get_all_devices(db)
        total_watts = round(sum(d["power_watts"] for d in all_devices), 1)
        active_count = len(list(filter(lambda x: x["is_on"], all_devices)))

        room_breakdown = {}
        for d in all_devices:
            r = d["room"]
            room_breakdown[r] = round(room_breakdown.get(r, 0.0) + d["power_watts"], 1)

        is_overload = total_watts > POWER_LIMIT_WATTS
        warning_msg = (
            f"⚠️ 警告：目前全屋負載 {total_watts}W，已超過安全上限 {POWER_LIMIT_WATTS}W！請關閉部分高耗電家電。"
            if is_overload
            else "✅ 目前全屋用電負載正常。"
        )
        hourly_total_cost = round((total_watts / 1000.0) * ELECTRICITY_RATE_NTD, 2)
        daily_total_cost = round(hourly_total_cost * 24, 1)
        monthly_total_cost = round(daily_total_cost * 30, 0)
        return {
            "total_devices": len(all_devices),
            "active_devices": active_count,
            "total_power_watts": total_watts,
            "power_limit_watts": POWER_LIMIT_WATTS,
            "is_overload": is_overload,
            "warning_message": warning_msg,
            "room_breakdown": room_breakdown,
            "electricity_rate_ntd": ELECTRICITY_RATE_NTD,
            "estimated_hourly_cost": hourly_total_cost,
            "estimated_daily_cost": daily_total_cost,
            "estimated_monthly_cost": monthly_total_cost,
        }