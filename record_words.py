import keyboard
import time
import re
import json
import os

# 脚本所在目录（兼容从任意位置运行）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


class KeyboardRecorder:
    def __init__(self):
        # 原全局变量 → 实例属性
        self.keyboard_input = []
        self.time_count_signal = 0
        self.prepare_write = []
        with open(os.path.join(SCRIPT_DIR, "param", "frame_config.json"), "r", encoding="utf-8") as f:
            config = json.load(f)
        self.stop_button = config["stop_button"]

        # 录制控制
        self.recording = False
        self.file_name = None
        self._hook_callback = None
        self.stop_event = None

    def add_delete(self, x):
        if not self.recording:
            return
        print(x)
        matches = re.findall(r'\((.*?)\)', str(x))
        time_start = time.time()
        time_start = int(time_start * 1000)
        if 'down' in matches[0]:
            self.keyboard_input.append([matches[0], [time_start - self.time_count_signal]])
            print("time_gap", time_start, self.time_count_signal, time_start - self.time_count_signal)
        elif 'up' in matches[0]:
            for i in range(len(self.keyboard_input) - 1, -1, -1):
                if self.keyboard_input[i][0] == matches[0].replace('up', 'down'):
                    self.keyboard_input[i][-1].append(time_start - self.time_count_signal)
                    self.keyboard_input[i][0] = self.keyboard_input[i][0].replace('down', "")

    def ready(self):
        """准备阶段：注册键盘 hook，但不记录数据"""
        self._hook_callback = lambda x: self.add_delete(x)
        keyboard.hook(self._hook_callback)
        self.recording = False
        print(" 键盘录制器已就绪，等待开始信号...")

    def start(self, file_name):
        """开始正式录制"""
        self.file_name = file_name
        self.keyboard_input = []
        self.time_count_signal = int(time.time() * 1000)
        self.recording = True
        print(" 开始录制键盘")

    def stop(self):
        """停止录制并保存"""
        self.recording = False
        if self._hook_callback:
            keyboard.unhook(self._hook_callback)
            self._hook_callback = None
        if self.file_name:
            with open(self.file_name, 'w', encoding="utf-8") as file:
                print("Recording")
                print(self.keyboard_input)
                for i in range(0, len(self.keyboard_input) - 1):
                    file.write(str(self.keyboard_input[i]) + '\n')
            print(f" 键盘保存完成：{self.file_name}")

    def run_recording(self):
        """等待停止键或外部信号后结束录制"""
        while True:
            if self.stop_event and self.stop_event.is_set():
                print(" 停止录制（键盘）- 共享信号")
                break
            if keyboard.is_pressed(self.stop_button):
                print(" 停止录制（键盘）- 按键")
                break
            time.sleep(0.05)
        self.stop()


if __name__ == '__main__':
    recorder = KeyboardRecorder()
    recorder.ready()
    input("按回车开始录制...")
    recorder.start(os.path.join(SCRIPT_DIR, "save", "dir2", "save2.txt"))
    recorder.run_recording()
