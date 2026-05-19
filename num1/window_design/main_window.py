import tkinter as tk
import os
import re
import json
import threading
import time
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
        self.work_path = "../save"
        self.load_window_config()
        if not os.path.exists(self.work_path):
            os.mkdir(self.work_path)
        self.saved_list = os.listdir(self.work_path)
        self.chosen_index = 0
        self.chosen_show_signal = None
        self.List1 = tk.Listbox(self, width=25)
        self.label = tk.Label(self, text="未选择任何文件")
        self.button1 = tk.Button(self, text="执行选中脚本")
        self.mouse_player_root = None
        self.mouse_viewer = None
        # 统一实例命名
        self.mouse_player = MousePlayer()
        self.keyboard_player = KeyboardSimulator()
        self.scroll_player = ScrollPlayer()
        self.packing()

    # 鼠标窗口关闭：只隐藏，不退出程序
    def close_mouse_window(self):
        if self.mouse_player_root:
            self.mouse_player_root.withdraw()

    def load_window_config(self):
        config_path = "../param/controller.json"
        default_width = 500
        default_height = 500
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                config = json.load(f)
            width = int(config.get("width", default_width))
            height = int(config.get("height", default_height))
        except:
            width = default_width
            height = default_height
        self.parent.geometry(f"{width}x{height}")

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
        config_path = os.path.join(self.work_path, "..", "param", "frame_config.json")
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

    # ===================== 新增：鼠标轨迹查看辅助函数（复用原有逻辑） =====================
    def _open_mouse_viewer(self, file_path):
        if self.mouse_player_root is None:
            self.mouse_player_root = tk.Toplevel(self.parent)
            self.mouse_player_root.protocol("WM_DELETE_WINDOW", self.close_mouse_window)
            self.mouse_viewer = Window_mouse(self.mouse_player_root)
        self.mouse_player_root.deiconify()
        self.mouse_viewer.start_show_mouse_movement(file_path)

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
                viewer = KeyboardTimelineViewer(self.parent)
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
                messagebox.showerror("错误", f"打开失败：{str(e)}")

    def packing(self):
        self.insert_saved_files(self.List1)
        self.List1.bind("<<ListboxSelect>>", lambda e: self.on_item_click(self.label, e))
        self.List1.bind("<Double-1>", self.change_names)
        self.List1.bind("<Button-3>", self.show_time)
        self.List1.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        self.label.pack(pady=10)

        # 录制按钮
        self.record_button = tk.Button(self, text="开始录制", bg="#FF6B6B", fg="white",
                                       font=("微软雅黑", 10, "bold"))
        self.record_button.pack(pady=5)
        self.record_button.config(command=self.start_record)

        # 播放按钮
        self.button1.pack(pady=5)
        self.button1.config(command=self.play)


if __name__ == "__main__":
    root = tk.Tk()
    root.title("鼠标键盘录制管理器")
    app = MainWindow(root)
    app.pack(fill=tk.BOTH, expand=True)
    root.mainloop()