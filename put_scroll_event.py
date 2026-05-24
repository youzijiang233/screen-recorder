import pyautogui
import csv
import json
import time
import os
import keyboard
from pathlib import Path

# 关闭 PyAutoGUI 防呆保护
pyautogui.FAILSAFE = False

PROJECT_ROOT = Path(__file__).resolve().parent


class ScrollPlayer:
    def __init__(self):
        self.PARAM_FOLDER = PROJECT_ROOT / "param"
        self.frame_interval = 0.0015
        self.start_button = 'f9'
        self.load_config()

    def load_config(self):
        """读取帧间隔配置"""
        try:
            config_path = os.path.join(self.PARAM_FOLDER, "frame_config.json")
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            self.frame_interval = config.get("frame_interval", 0.0015)
            self.start_button = config.get("start_play_button", "f10")
        except:
            self.frame_interval = 0.0015

    def load_data(self, csv_file_path):
        """
        加载滚轮 CSV 数据
        格式：frame_index, direction, amount
        """
        data = []
        with open(csv_file_path, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            for row in reader:
                frame_index = int(row[0])
                direction = int(row[1])
                amount = int(row[2])
                data.append([frame_index, direction, amount])
        return data

    def play(self, csv_file_path):
        """
        播放指定滚轮 CSV 文件
        """
        data = self.load_data(csv_file_path)
        print(f"开始回放滚轮，共 {len(data)} 帧")

        # 等待触发键
        while True:
            if keyboard.is_pressed(self.start_button):
                break
            time.sleep(0.01)

        for frame_index, direction, amount in data:
            if direction != 0 and amount > 0:
                scroll_value = direction * amount
                pyautogui.scroll(scroll_value*120)
                print(f" 帧{frame_index}: 滚动 {scroll_value}")
            time.sleep(self.frame_interval)

        print("滚轮回放完成！")


if __name__ == "__main__":
    # pyautogui.scroll(-1000)  # -1 = 向下1格，1 = 向上1格
    player = ScrollPlayer()
    player.play(str(PROJECT_ROOT / "save" / "scroll_event.csv"))
