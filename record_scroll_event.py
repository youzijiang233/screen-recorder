import time
import csv
import os
import json
import threading
from pathlib import Path
from pynput import mouse
import keyboard

PROJECT_ROOT = Path(__file__).resolve().parent


class ScrollRecorder:
    def __init__(self):
        # 配置初始化
        save_dir = PROJECT_ROOT / "save"
        if not save_dir.exists():
            save_dir.mkdir(parents=True)

        with open(PROJECT_ROOT / "param" / "frame_config.json", "r", encoding="utf-8") as f:
            config = json.load(f)
        self.frame_interval = config["frame_interval"]
        self.stop_button = config["stop_button"]

        # 滚轮状态变量（帧采样）
        self.scroll_count = 0       # 当前帧内滚轮触发次数
        self.scroll_direction = 0   # 1=上, 0=不动, -1=下
        self.scroll_data = []       # [[frame_index, direction, amount], ...]
        self.frame_index = 0
        self.listener = None
        self.lock = threading.Lock()

    def on_scroll(self, x, y, dx, dy):
        """监听滚轮事件，每触发一次计数加一，方向取最新触发方向"""
        with self.lock:
            self.scroll_count += 1
            self.scroll_direction = 1 if dy > 0 else -1
            print('滚轮触发 at ({0}, {1}) dx={2} dy={3}，当前帧计数={4}'.format(
                x, y, dx, dy, self.scroll_count))

    def start_record(self, file_path):
        """开始录制滚轮事件，帧采样"""
        # 启动监听
        self.listener = mouse.Listener(on_scroll=self.on_scroll)
        self.listener.start()

        print(" 开始录制滚轮，按 F10 停止")
        print(f" 帧间隔：{self.frame_interval}s")

        # 主循环：帧采样
        while True:
            if keyboard.is_pressed(self.stop_button):
                print(" 停止录制")
                break

            with self.lock:
                count = self.scroll_count
                direction = self.scroll_direction
                # 重置当前帧状态
                self.scroll_count = 0
                self.scroll_direction = 0

            # 确定方向和格数
            amount = count
            if count == 0:
                direction = 0
                amount = 0

            self.scroll_data.append([self.frame_index, direction, amount])
            self.frame_index += 1
            time.sleep(self.frame_interval)

        self.listener.stop()
        self.save_to_csv(file_path)

    def save_to_csv(self, file_path):
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            csv_writer = csv.writer(csvfile)
            for event in self.scroll_data:
                csv_writer.writerow(event)
        print(f" 保存完成：{file_path}，共 {len(self.scroll_data)} 帧")


if __name__ == '__main__':
    recorder = ScrollRecorder()
    recorder.start_record(file_path=str(PROJECT_ROOT / "save" / "scroll_event.csv"))
