from abc import ABC, abstractmethod
from typing import List

# 設計模式 1：Factory Pattern (工廠模式)
class SmartDevice(ABC):
    def __init__(self, name: str, setting_value: int, is_on: bool):
        self.name = name
        self.setting_value = setting_value
        self.is_on = is_on

    @abstractmethod
    def calculate_power(self) -> float:
        pass

class AirConditioner(SmartDevice):
    def calculate_power(self) -> float:
        if not self.is_on:
            return 0.0
        diff = max(0, 28 - self.setting_value)
        return round(850.0 + diff * 70.0, 1)

class SmartLight(SmartDevice):
    def calculate_power(self) -> float:
        if not self.is_on:
            return 0.0

        return round(20.0 * (self.setting_value / 100.0), 1)

class Dehumidifier(SmartDevice):
    def calculate_power(self) -> float:
        return 260.0 if self.is_on else 0.0

class SmartTV(SmartDevice):
    def calculate_power(self) -> float:
        if not self.is_on:
            return 0.0

        return round(80.0 + 20.0 * (self.setting_value / 100.0), 1)

class ElectricFan(SmartDevice):
    def calculate_power(self) -> float:
        if not self.is_on:
            return 0.0
        return round(10.0 + 45.0 * (self.setting_value / 100.0), 1)

class AirPurifier(SmartDevice):
    def calculate_power(self) -> float:
        if not self.is_on:
            return 0.0
        return round(15.0 + 45.0 * (self.setting_value / 100.0), 1)

class DeviceFactory:
    @staticmethod
    def create_device(device_type: str, name: str, setting_value: int, is_on: bool) -> SmartDevice:
        mapping = {
            "ac": AirConditioner,
            "light": SmartLight,
            "dehumidifier": Dehumidifier,
            "tv": SmartTV,                 
            "fan": ElectricFan,             
            "air_purifier": AirPurifier,    
        }
        device_class = mapping.get(device_type.lower())
        if not device_class:
            raise ValueError(f"不支援的設備類型: {device_type}")
        return device_class(name, setting_value, is_on)
        
# 設計模式 2：Strategy Pattern (策略模式)
class SceneStrategy(ABC):
    @abstractmethod
    def apply(self, devices: List[dict]) -> str:
        """套用情境規則修改設備狀態，並回傳執行結果說明"""
        pass

class AwaySceneStrategy(SceneStrategy):
    """離家模式：關閉所有冷氣與電燈，僅保留除濕機運轉"""
    def apply(self, devices: List[dict]) -> str:
        for d in devices:
            if d["device_type"] == "dehumidifier":
                d["is_on"] = True
            else:
                d["is_on"] = False
        return "已啟動【離家節能模式】：關閉全屋冷氣與電燈，僅保留除濕機。"

class SleepSceneStrategy(SceneStrategy):
    """睡眠模式：關閉客廳設備，臥室冷氣設為舒眠 27 度、臥室燈光調暗至 10%"""
    def apply(self, devices: List[dict]) -> str:
        for d in devices:
            if d["room"] == "臥室":
                d["is_on"] = True
                if d["device_type"] == "ac":
                    d["setting_value"] = 27
                elif d["device_type"] == "light":
                    d["setting_value"] = 10
            else:
                d["is_on"] = False
        return "已啟動【睡眠模式】：關閉其他房間設備，臥室調整為舒眠溫度與微光。"

class HomeSceneStrategy(SceneStrategy):
    """回家模式：開啟客廳與書房的主要電燈(80%)與冷氣(25度)"""
    def apply(self, devices: List[dict]) -> str:
        for d in devices:
            if d["room"] in ["客廳", "書房"]:
                d["is_on"] = True
                if d["device_type"] == "ac":
                    d["setting_value"] = 25
                elif d["device_type"] == "light":
                    d["setting_value"] = 80
        return "已啟動【回家舒適模式】：已開啟客廳與書房照明及空調。"

class SceneContext:
    """策略執行環境"""
    @staticmethod
    def execute_scene(scene_name: str, devices: List[dict]) -> str:
        strategies = {
            "away": AwaySceneStrategy(),
            "sleep": SleepSceneStrategy(),
            "home": HomeSceneStrategy()
        }
        strategy = strategies.get(scene_name.lower())
        if not strategy:
            raise ValueError(f"無效的情境模式名稱: {scene_name}")
        return strategy.apply(devices)
