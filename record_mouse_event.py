from pynput import mouse
import keyboard
import csv
import time
import os
import json
import threading

# 脚本所在目录（兼容从任意位置运行）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class MouseRecorder:
    def __init__(self):
        # 配置初始化
        save_dir = os.path.join(SCRIPT_DIR, "save")
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        with open(os.path.join(SCRIPT_DIR, "param", "frame_config.json"), "r", encoding="utf-8") as f:
            config = json.load(f)
        self.frame_interval = config["frame_interval"]
        self.stop_button = config["stop_button"]

        # 鼠标状态变量
        self.current_x = 0
        self.current_y = 0
        self.left_state = 0
        self.right_state = 0
        self.scroll_direction = 0   # 1=上, 0=不动, -1=下
        self.scroll_count = 0       # 单位帧间隔内触发的滚轮格数
        self.mouse_movement = []
        self.start_time = time.time()
        self.listener = None
        self.lock = threading.Lock()

        # 录制控制
        self.recording = False
        self.file_path = None
        self._running = False
        self.stop_event = None

    # 鼠标移动监听
    def on_move(self, x, y):
        self.current_x = x
        self.current_y = y

    # 鼠标点击监听
    def on_click(self, x, y, button, pressed):
        if button == mouse.Button.left:
            self.left_state = 1 if pressed else 0
        if button == mouse.Button.right:
            self.right_state = 1 if pressed else 0

    # 鼠标滚轮监听：单位帧间隔内累加格数
    def on_scroll(self, x, y, dx, dy):
        with self.lock:
            self.scroll_count += abs(dy)
            self.scroll_direction = 1 if dy > 0 else -1
        print('Scrolled at ({0}, {1}) dx={2} dy={3}, 累计格数={4}'.format(
            x, y, dx, dy, self.scroll_count))

    def ready(self):
        """准备阶段：启动监听器，但不记录数据到文件"""
        self.listener = mouse.Listener(
            on_move=self.on_move,
            on_click=self.on_click,
            on_scroll=self.on_scroll
        )
        self.listener.start()
        self.recording = False
        self._running = True
        print(" 鼠标录制器已就绪，等待开始信号...")

    def start(self, file_path):
        """开始正式录制"""
        self.file_path = file_path
        self.mouse_movement = []
        self.start_time = time.time()
        self.recording = True
        print(" 开始录制鼠标")

    def stop(self):
        """停止录制并保存"""
        self.recording = False
        self._running = False
        if self.file_path:
            self.save_to_csv(self.file_path)
        if self.listener:
            self.listener.stop()

    def run_sampling(self):
        """采样循环：在后台线程中运行，同时监听停止键"""
        while self._running:
            if self.stop_event and self.stop_event.is_set():
                print(" 停止录制（鼠标）- 共享信号")
                break
            if keyboard.is_pressed(self.stop_button):
                print(" 停止录制（鼠标）- 按键")
                break

            if self.recording:
                with self.lock:
                    direction = self.scroll_direction
                    count = self.scroll_count
                    self.scroll_direction = 0
                    self.scroll_count = 0

                self.mouse_movement.append([
                    self.current_x,
                    self.current_y,
                    self.left_state,
                    self.right_state,
                    direction,
                    count
                ])

            time.sleep(self.frame_interval)

        self.stop()

    # 保存CSV文件（接收外部路径参数）
    def save_to_csv(self, file_path):
        with open(file_path, 'w', newline='') as csvfile:
            csv_writer = csv.writer(csvfile)
            print(len(self.mouse_movement))
            for event in self.mouse_movement:
                print(event)
                if event[0] != 0 or event[1] != 0:
                    csv_writer.writerow(event)
        print(f" 保存完成：{file_path}")


# 启动录制（外部传入路径）
if __name__ == '__main__':
    recorder = MouseRecorder()
    recorder.ready()
    input("按回车开始录制...")
    recorder.start(os.path.join(SCRIPT_DIR, "save", "mouse_movement.csv"))
    recorder.run_sampling()
