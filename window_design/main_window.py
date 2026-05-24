import tkinter as tk
import os
import re
import sys
import json
import threading
import time
import traceback
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
WINDOW_DESIGN_DIR = Path(__file__).resolve().parent
for _p in (str(PROJECT_ROOT), str(WINDOW_DESIGN_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import keyboard
from tkinter import messagebox

# 导入统一
from put_keyboard import KeyboardSimulator
from put_mouse_event import MousePlayer
from put_scroll_event import ScrollPlayer
from show_mouse_movement import Window_mouse
from show_keyboard_timeline import KeyboardTimelineViewer

from record_mouse_event import MouseRecorder
from record_words import KeyboardRecorder


class MainWindow(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.work_path = str(PROJECT_ROOT / "save")
        self.load_window_config()
        if not os.path.exists(self.work_path):
            os.mkdir(self.work_path)
        self.saved_list = os.listdir(self.work_path)
        self.chosen_index = 0
        self.chosen_show_signal = None
        self.List1 = None
        self.label = tk.Label(self, text="未选择任何文件")
        self.mouse_player_root = None
        self.mouse_viewer = None
        # 统一实例命名
        self.mouse_player = MousePlayer()
        self.keyboard_player = KeyboardSimulator()
        self.scroll_player = ScrollPlayer()
        # 重复播放次数（默认1）
        self.repeat_count = 1
        self.packing()

    def load_window_config(self):
        config_path = PROJECT_ROOT / "param" / "controller.json"
        default_width = 700
        default_height = 500
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            width = int(config.get("width", default_width))
            height = int(config.get("height", default_height))
        except:
            width = default_width
            height = default_height
        self.winfo_toplevel().geometry(f"{width}x{height}")

    def on_item_click(self, label1, event):
        try:
            index = event.widget.curselection()[0]
            self.chosen_index = index
            value = event.widget.get(index)
            label1.config(text=f"已选择：{value}")
        except IndexError:
            pass

    def rename_item(self, index, entry, text):
        new_text = entry.get().strip()
        if not new_text:
            entry.destroy()
            return
        self.List1.delete(index)
        self.List1.insert(index, new_text)
        entry.destroy()
        for filename in self.saved_list:
            base, ext = os.path.splitext(filename)
            if base == text:
                old_path = os.path.join(self.work_path, filename)
                new_path = os.path.join(self.work_path, new_text + ext)
                if os.path.exists(old_path):
                    os.rename(old_path, new_path)
        self.refresh_list()

    def change_names(self, event):
        index = self.List1.nearest(event.y)
        text = self.List1.get(index)
        entry = tk.Entry(self)
        entry.insert(0, text)
        entry.place(x=event.x, y=event.y)
        entry.focus_set()
        entry.bind("<Return>", lambda e: self.rename_item(index, entry, text))
        entry.bind("<FocusOut>", lambda e: self.rename_item(index, entry, text))

    def refresh_list(self):
        self.List1.delete(0, tk.END)
        self.saved_list = os.listdir(self.work_path)
        for file_name in self.saved_list:
            self.List1.insert(tk.END, file_name)

    def insert_saved_files(self, listbox):
        self.refresh_list()

    # ===================== 新增：录制功能 =====================
    def get_next_dir_name(self):
        """自动生成 dir1, dir2, ... 文件夹名"""
        n = 1
        while True:
            dir_name = f"dir{n}"
            dir_path = os.path.join(self.work_path, dir_name)
            if not os.path.exists(dir_path):
                return dir_name
            n += 1

    def _load_record_config(self):
        """读取录制相关配置"""
        config_path = PROJECT_ROOT / "param" / "frame_config.json"
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            return config.get("start_record_button", "f9"), config.get("stop_button", "f10")
        except:
            return "f9", "f10"

    def start_record(self):
        """录制流程：点击按钮 → 初始化就绪 → 按F9开始 → 按F10停止 → 保存"""
        def record_task():
            start_key, stop_key = self._load_record_config()

            # 1. 创建文件夹
            dir_name = self.get_next_dir_name()
            dir_path = os.path.join(self.work_path, dir_name)
            os.makedirs(dir_path, exist_ok=True)

            mouse_path = os.path.join(dir_path, "mouse.csv")
            keyboard_path = os.path.join(dir_path, "keyboard.txt")

            # 2. 初始化录制器（启动监听器，但不记录）
            mouse_recorder = MouseRecorder()
            keyboard_recorder = KeyboardRecorder()
            mouse_recorder.ready()
            keyboard_recorder.ready()

            # 2.5 创建共享停止信号，确保按一次停止键就能同时停止所有录制
            stop_event = threading.Event()
            mouse_recorder.stop_event = stop_event
            keyboard_recorder.stop_event = stop_event

            def wait_stop_key():
                keyboard.wait(stop_key)
                print(" 停止键被按下，发送共享停止信号")
                stop_event.set()

            threading.Thread(target=wait_stop_key, daemon=True).start()

            # 3. 等待开始录制按键
            self.after(0, lambda: self.label.config(
                text=f"准备就绪，按 [{start_key.upper()}] 开始录制，[{stop_key.upper()}] 停止"
            ))
            while True:
                if keyboard.is_pressed(start_key):
                    break
                time.sleep(0.05)

            # 4. 同时开始正式录制
            mouse_recorder.start(mouse_path)
            keyboard_recorder.start(keyboard_path)
            self.after(0, lambda: self.label.config(text=f"录制中... 按 [{stop_key.upper()}] 停止"))

            # 5. 在后台线程运行采样循环
            t1 = threading.Thread(target=mouse_recorder.run_sampling, daemon=True)
            t2 = threading.Thread(target=keyboard_recorder.run_recording, daemon=True)
            t1.start()
            t2.start()
            t1.join()
            t2.join()

            # 6. 录制完成后刷新 UI
            self.after(0, self.refresh_list)
            self.after(0, lambda: self.label.config(text=f"录制完成：{dir_name}"))

        threading.Thread(target=record_task, daemon=True).start()
        self.label.config(text="初始化录制器...")

    # 统一调用方式：复用实例，不重复创建
    def play(self):
        # 读取并校验重复次数
        try:
            repeat = int(self.repeat_entry.get().strip())
            if repeat < 1:
                repeat = 1
                self.repeat_entry.delete(0, tk.END)
                self.repeat_entry.insert(0, "1")
        except ValueError:
            repeat = 1
            self.repeat_entry.delete(0, tk.END)
            self.repeat_entry.insert(0, "1")

        self.label.config(text=f"准备播放，将重复 {repeat} 次...")

        for i in range(repeat):
            self.label.config(text=f"播放中... 第 {i+1}/{repeat} 次")
            result = self._play_single()
            if result == "error":
                self.label.config(text=f"播放出错（第 {i+1} 次）")
                return "error"

        self.label.config(text=f"播放完成（共 {repeat} 次）")
        return "success"

    def _play_single(self):
        path = os.path.join(self.work_path, self.List1.get(self.chosen_index))
        print("执行：", path)
        if not os.path.exists(path):
            return "error"
        # 处理文件夹 → 多线程并行执行
        if os.path.isdir(path):
            files = os.listdir(path)
            found = False
            thread_list = []
            for f in files:
                fp = os.path.join(path, f)
                if not os.path.isfile(fp):
                    continue
                # 键盘统一调用
                if f.lower().endswith(".txt"):
                    t = threading.Thread(target=self.keyboard_player.react_keyboard, args=(fp,), daemon=True)
                    thread_list.append(t)
                    found = True
                # 滚轮统一调用
                elif f.lower().endswith(".csv") and "scroll" in f.lower():
                    t = threading.Thread(target=self.scroll_player.play, args=(fp,), daemon=True)
                    thread_list.append(t)
                    found = True
                # 鼠标统一调用（复用实例，和键盘完全一致）
                elif f.lower().endswith(".csv"):
                    def run_csv(csv_path):
                        self.mouse_player.play(csv_path)

                    t = threading.Thread(target=run_csv, args=(fp,), daemon=True)
                    thread_list.append(t)
                    found = True
            for t in thread_list:
                t.start()
            if not found:
                return "error"
        elif os.path.isfile(path):
            if path.lower().endswith(".txt"):
                t = threading.Thread(target=self.keyboard_player.react_keyboard, args=(path,), daemon=True)
                t.start()
            elif path.lower().endswith(".csv") and "scroll" in path.lower():
                t = threading.Thread(target=self.scroll_player.play, args=(path,), daemon=True)
                t.start()
            elif path.lower().endswith(".csv"):
                t = threading.Thread(target=self.mouse_player.play, args=(path,), daemon=True)
                t.start()
            else:
                return "error"
        else:
            return "error"
        return "success"

    def apply_repeat_count(self):
        """校验并应用重复次数设置"""
        try:
            val = int(self.repeat_entry.get().strip())
            if val < 1:
                val = 1
        except ValueError:
            val = 1
        self.repeat_entry.delete(0, tk.END)
        self.repeat_entry.insert(0, str(val))
        self.repeat_count = val
        self.label.config(text=f"重复次数已设置为：{val}")

    def close_menu(self, event=None):
        if self.chosen_show_signal:
            self.chosen_show_signal.destroy()
            self.chosen_show_signal = None

    def show_time(self, event):
        index = self.List1.nearest(event.y)
        if index < 0:
            return
        self.List1.selection_clear(0, tk.END)
        self.List1.selection_set(index)
        self.chosen_index = index
        self.close_menu()
        x = self.winfo_pointerx() + 10
        y = self.winfo_pointery() + 10
        self.chosen_show_signal = tk.Toplevel(self)
        self.chosen_show_signal.geometry(f"200x80+{x}+{y}")
        self.chosen_show_signal.overrideredirect(True)
        self.chosen_show_signal.attributes("-topmost", True)
        self.chosen_show_signal.bind("<FocusOut>", self.close_menu)
        self.chosen_show_signal.bind("<Button-1>", self.close_menu)
        lb = tk.Listbox(self.chosen_show_signal, height=2)
        lb.insert(0, "查看键盘录制")
        lb.insert(1, "查看鼠标轨迹")
        lb.pack(fill=tk.BOTH, expand=True)
        lb.bind("<<ListboxSelect>>", self.shown_save)
        lb.focus_set()

    # ===================== 新增：鼠标轨迹查看辅助函数 =====================
    def _open_mouse_viewer(self, file_path):
        root = tk.Toplevel(self.winfo_toplevel())
        root.protocol("WM_DELETE_WINDOW", lambda: root.destroy())
        mouse_viewer = Window_mouse(root)
        mouse_viewer.start_show_mouse_movement(file_path)

    # ===================== 修改：支持文件夹自动遍历查找 =====================
    def shown_save(self, event):
        idx = event.widget.curselection()[0]
        opt = event.widget.get(idx)
        file_name = self.List1.get(self.chosen_index)
        file_path = os.path.join(self.work_path, file_name)
        print(f"选择：{opt}，文件/文件夹：{file_name}")
        self.close_menu()

        # 配置目标类型参数
        if opt == "查看键盘录制":
            target_ext = ".txt"
            error_msg = "文件夹中未找到TXT键盘文件！"

            def viewer_func(path):
                viewer = KeyboardTimelineViewer(self.winfo_toplevel())
                viewer.load_and_draw(path)
        elif opt == "查看鼠标轨迹":
            target_ext = ".csv"
            error_msg = "文件夹中未找到CSV鼠标轨迹文件！"
            viewer_func = self._open_mouse_viewer
        else:
            return

        # 统一处理文件和文件夹
        if os.path.isfile(file_path):
            # 单个文件：检查扩展名
            if not file_path.lower().endswith(target_ext):
                messagebox.showerror("错误", f"仅支持查看{target_ext.upper()}文件！")
                return
            try:
                viewer_func(file_path)
            except Exception as e:
                traceback.print_exc()
                messagebox.showerror("错误", f"打开失败：{str(e)}")

        elif os.path.isdir(file_path):
            # 文件夹：遍历查找所有符合条件的文件（不递归子文件夹）
            target_files = []
            for f in os.listdir(file_path):
                full_path = os.path.join(file_path, f)
                if os.path.isfile(full_path) and f.lower().endswith(target_ext):
                    target_files.append(full_path)

            if not target_files:
                messagebox.showerror("错误", error_msg)
                return

            # 多个文件提示
            if len(target_files) > 1:
                messagebox.showinfo("提示", f"找到{len(target_files)}个符合条件的文件，将打开第一个")

            try:
                viewer_func(target_files[0])
            except Exception as e:
                traceback.print_exc()
                messagebox.showerror("错误", f"打开失败：{str(e)}")

    def _build_help_panel(self, parent):
        """构建快捷键说明面板"""
        help_frame = tk.LabelFrame(parent, text="快捷键说明", font=("微软雅黑", 9, "bold"),
                                    bg="#F5F5F5", fg="#333333")
        help_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

        # 快捷键数据
        hotkeys = [
            ("F9", "开始录制 / 开始播放"),
            ("F10", "停止录制"),
            ("左键双击", "重命名文件/文件夹"),
            ("右键单击", "查看键盘录制 / 鼠标轨迹"),
        ]

        for i, (key, desc) in enumerate(hotkeys):
            row = tk.Frame(help_frame, bg="#F5F5F5")
            row.pack(fill=tk.X, padx=5, pady=1)
            key_lbl = tk.Label(row, text=key, font=("微软雅黑", 8, "bold"),
                               bg="#E0E0E0", fg="#1a1a1a", width=12, relief="solid", bd=1)
            key_lbl.pack(side=tk.LEFT, padx=(0, 5))
            desc_lbl = tk.Label(row, text=desc, font=("微软雅黑", 8),
                                bg="#F5F5F5", fg="#333333", anchor="w")
            desc_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def packing(self):
        # ===== 主布局：左右分栏 =====
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        # ---- 左侧：文件列表 ----
        left_frame = tk.Frame(self)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        left_frame.rowconfigure(0, weight=1)
        left_frame.columnconfigure(0, weight=1)

        self.List1 = tk.Listbox(left_frame, width=25)
        self.insert_saved_files(self.List1)
        self.List1.bind("<<ListboxSelect>>", lambda e: self.on_item_click(self.label, e))
        self.List1.bind("<Double-1>", self.change_names)
        self.List1.bind("<Button-3>", self.show_time)
        self.List1.grid(row=0, column=0, sticky="nsew")

        # 文件列表下方小提示
        tip = tk.Label(left_frame, text="双击重命名  |  右键查看",
                       font=("微软雅黑", 7), fg="#888888")
        tip.grid(row=1, column=0, pady=(2, 0))

        # ---- 右侧：控制面板 + 快捷键说明 ----
        right_frame = tk.Frame(self)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)

        # 状态标签
        self.label.config(font=("微软雅黑", 9), fg="#555555", wraplength=300)
        self.label.pack(in_=right_frame, pady=(0, 10), fill=tk.X)

        # 重复次数设置
        self.repeat_frame = tk.Frame(right_frame)
        self.repeat_frame.pack(pady=5, fill=tk.X)
        self.repeat_label = tk.Label(self.repeat_frame, text="重复次数：",
                                      font=("微软雅黑", 9))
        self.repeat_label.pack(side=tk.LEFT)
        self.repeat_entry = tk.Entry(self.repeat_frame, width=6,
                                      font=("微软雅黑", 9), justify="center")
        self.repeat_entry.insert(0, "1")
        self.repeat_entry.pack(side=tk.LEFT, padx=3)
        self.repeat_apply_btn = tk.Button(self.repeat_frame, text="应用",
                                          command=self.apply_repeat_count,
                                          font=("微软雅黑", 8), width=6)
        self.repeat_apply_btn.pack(side=tk.LEFT, padx=3)

        # 操作按钮区
        btn_frame = tk.Frame(right_frame)
        btn_frame.pack(pady=10, fill=tk.X)

        self.record_button = tk.Button(btn_frame, text="▶ 开始录制", bg="#FF6B6B",
                                       fg="white", font=("微软雅黑", 10, "bold"),
                                       width=14, height=1)
        self.record_button.pack(pady=3)
        self.record_button.config(command=self.start_record)

        self.button1 = tk.Button(btn_frame, text="▶ 执行选中脚本", font=("微软雅黑", 10, "bold"),
                                 bg="#4ECDC4", fg="white", width=14, height=1)
        self.button1.pack(pady=3)
        self.button1.config(command=self.play)

        # 设置按钮
        self.settings_btn = tk.Button(btn_frame, text="⚙ 设置", font=("微软雅黑", 9),
                                      bg="#6C7A89", fg="white", width=14, height=1)
        self.settings_btn.pack(pady=3)
        self.settings_btn.config(command=self.open_settings)

        # 快捷键说明面板
        self._build_help_panel(right_frame)

    def open_settings(self):
        SettingsWindow(self.winfo_toplevel(), self)


class SettingsWindow:
    def __init__(self, parent, main_window):
        self.main_window = main_window
        self.root = tk.Toplevel(parent)
        self.root.title("参数设置")
        self.root.geometry("400x500")
        self.root.attributes("-topmost", True)
        self.root.resizable(False, False)

        self.controller_path = PROJECT_ROOT / "param" / "controller.json"
        self.frame_config_path = PROJECT_ROOT / "param" / "frame_config.json"

        self.controller_data = self._load_json(self.controller_path)
        self.frame_data = self._load_json(self.frame_config_path)

        self.entries = {}

        self.build_ui()

    def _load_json(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def _save_json(self, path, data):
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            messagebox.showerror("保存失败", str(e))
            return False

    def build_ui(self):
        # 滚动区域
        canvas = tk.Canvas(self.root, highlightthickness=0)
        scrollbar = tk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas)

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=380)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # === controller.json ===
        tk.Label(scroll_frame, text="窗口配置 (controller.json)",
                 font=("微软雅黑", 10, "bold"), fg="#333").pack(anchor="w", padx=10, pady=(10, 5))
        self._add_param(scroll_frame, "窗口宽度", "width", self.controller_data.get("width", 500), "controller")
        self._add_param(scroll_frame, "窗口高度", "height", self.controller_data.get("height", 500), "controller")

        tk.Frame(scroll_frame, height=2, bg="#ccc").pack(fill=tk.X, padx=10, pady=10)

        # === frame_config.json ===
        tk.Label(scroll_frame, text="录制/播放配置 (frame_config.json)",
                 font=("微软雅黑", 10, "bold"), fg="#333").pack(anchor="w", padx=10, pady=(5, 5))
        self._add_param(scroll_frame, "帧间隔(秒)", "frame_interval",
                        self.frame_data.get("frame_interval", 0.0015), "frame")
        self._add_param(scroll_frame, "窗口缩放", "window_scale",
                        self.frame_data.get("window_scale", 1.5), "frame")
        self._add_param(scroll_frame, "开始录制键", "start_record_button",
                        self.frame_data.get("start_record_button", "f9"), "frame")
        self._add_param(scroll_frame, "开始播放键", "start_play_button",
                        self.frame_data.get("start_play_button", "f9"), "frame")
        self._add_param(scroll_frame, "停止录制键", "stop_button",
                        self.frame_data.get("stop_button", "f10"), "frame")
        self._add_param(scroll_frame, "滚轮倍率", "scroll_multiplier",
                        self.frame_data.get("scroll_multiplier", 120), "frame")

        # 保存按钮
        save_btn = tk.Button(scroll_frame, text="💾 保存并关闭", bg="#4CAF50", fg="white",
                             font=("微软雅黑", 10, "bold"), command=self.save_all)
        save_btn.pack(pady=15)

        # 提示
        tk.Label(scroll_frame, text="提示：按键名如 f9、f10、a、space 等\n保存后需重启程序生效",
                 font=("微软雅黑", 7), fg="#888").pack(pady=(0, 10))

    def _add_param(self, parent, label_text, key, value, section):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, padx=10, pady=3)
        tk.Label(row, text=f"{label_text}：", font=("微软雅黑", 9), width=14, anchor="e").pack(side=tk.LEFT)
        entry = tk.Entry(row, font=("微软雅黑", 9), width=18)
        entry.insert(0, str(value))
        entry.pack(side=tk.LEFT, padx=5)
        self.entries[(section, key)] = entry

    def save_all(self):
        for (section, key), entry in self.entries.items():
            raw = entry.get().strip()
            try:
                # 尝试转数字
                if "." in raw:
                    val = float(raw)
                else:
                    val = int(raw)
            except ValueError:
                val = raw  # 保持字符串（如 f9）
            if section == "controller":
                self.controller_data[key] = val
            else:
                self.frame_data[key] = val

        ok1 = self._save_json(self.controller_path, self.controller_data)
        ok2 = self._save_json(self.frame_config_path, self.frame_data)
        if ok1 and ok2:
            self.main_window.label.config(text="参数已保存，重启后生效")
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("鼠标键盘录制管理器")
    app = MainWindow(root)
    app.pack(fill=tk.BOTH, expand=True)
    root.mainloop()
