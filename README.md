# screen-recorder

一个基于 Python + Tkinter 的鼠标键盘录制 / 回放工具，定位类似按键精灵：录下你在屏幕上的鼠标轨迹、按键、滚轮操作，之后可一键重放或重复执行。所有数据以可读的 CSV / TXT 文件保存在本地，可直接查看、编辑、分发。

## 功能特性

- **三类事件录制**：鼠标位置与左右键状态、键盘按键时序、滚轮滚动
- **同步录制**：鼠标和键盘共享停止信号，单次按键即可同时结束所有录制
- **回放控制**：单次或重复 N 次回放，文件夹形式的录制可多线程并行播放
- **轨迹可视化**：半透明全屏覆盖窗口动态重绘鼠标轨迹，悬停可查看详细信息
- **键盘时间线**：把按键事件画成可缩放、可拖拽编辑的时间线，支持就地保存修改
- **GUI 参数面板**：帧间隔、热键、滚轮倍率、窗口尺寸等参数在界面里直接修改

## 系统要求

- **操作系统**：仅支持 Windows（轨迹可视化使用了 Win32 透明窗口 API）
- **Python**：3.11 或更高版本
- **硬件**：无特殊要求

## 安装

```bash
pip install pynput keyboard pyautogui Pillow scipy
```

`tkinter` 随 Python 标准库安装，通常无需单独配置。

> 部分 Windows 环境下 `keyboard` 库需要管理员权限才能监听全局热键和按键事件。如果运行时出现权限错误，请用管理员身份启动终端。

## 运行

主入口为仓库根目录的 [主页面.py](主页面.py)：

```bash
python 主页面.py
```

所有资源路径基于 `__file__` 绝对定位，从任意工作目录启动均可。也可以直接调试主功能窗口：

```bash
python window_design/main_window.py
```

也可以直接运行各录制 / 回放模块，进行单独测试：

```bash
python record_mouse_event.py     # 命令行方式录制鼠标
python put_mouse_event.py        # 命令行方式回放鼠标
python record_words.py           # 命令行方式录制键盘
python put_keyboard.py           # 命令行方式回放键盘
python record_scroll_event.py    # 命令行方式录制滚轮
python put_scroll_event.py       # 命令行方式回放滚轮
```

## 使用说明

启动主窗口后：

| 操作 | 行为 |
|---|---|
| 点击 **▶ 开始录制** | 自动建立 `dir1/dir2/...` 文件夹，按 `F8` 开始正式录制，按 `F10` 停止 |
| 选中条目，点击 **▶ 执行选中脚本** | 按 `F8` 触发，按"重复次数"输入框设定的次数循环回放 |
| 列表项 **双击** | 重命名当前文件 / 文件夹（同名前缀的多个文件会同时重命名） |
| 列表项 **右键** | 弹出菜单：查看键盘录制（时间线视图）/ 查看鼠标轨迹（覆盖层视图） |
| 点击 **⚙ 设置** | 修改 `param/` 下的两个 JSON 配置，保存后重启生效 |

默认热键由 [param/frame_config.json](param/frame_config.json) 控制，开箱即用为：

- `F8` – 开始录制 / 开始回放
- `F10` – 停止录制

## 配置说明

### [param/controller.json](param/controller.json)

控制主窗口尺寸：

```json
{
    "height": 500,
    "width": 500
}
```

### [param/frame_config.json](param/frame_config.json)

控制录制和回放的核心参数：

| 字段 | 说明 | 默认值 |
|---|---|---|
| `frame_interval` | 采样 / 回放帧间隔（秒），值越小精度越高 | `0.0015` |
| `window_scale` | Windows 显示缩放倍率，影响坐标换算 | `1.5` |
| `start_record_button` | 开始录制热键 | `f8` |
| `start_play_button` | 开始回放热键 | `f8` |
| `stop_button` | 停止录制热键 | `f10` |
| `scroll_multiplier` | 滚轮回放倍率（Windows 标准每格 120） | `120` |

## 文件格式

录制结果保存在 [save/](save/) 下，每次录制建立独立子目录（`dir1`、`dir2` 依次递增）。

- **mouse.csv** – 每帧一行：`x, y, 左键状态, 右键状态, 滚轮方向, 滚轮格数`
- **keyboard.txt** – 每行一个按键事件：`['<key> down', [按下时间ms, 释放时间ms]]`
- **scroll_event.csv**（独立录制时）– 每帧一行：`帧序号, 方向, 触发次数`

时间均以毫秒为单位，相对录制起点。

## 项目结构

```
screen-recorder/
├── 主页面.py                       # 程序入口（带导航栏的多页面壳）
├── window_design/
│   ├── main_window.py              # 主功能窗口（录制 / 回放 / 设置）
│   ├── show_mouse_movement.py      # 鼠标轨迹可视化（半透明全屏覆盖）
│   ├── show_keyboard_timeline.py   # 键盘时间线视图（可拖拽编辑）
│   ├── second_window.py            # 备用窗口
│   └── read_saved_files.py
├── record_mouse_event.py           # 鼠标录制（位置 + 按键 + 滚轮）
├── record_words.py                 # 键盘录制（按下 / 释放配对）
├── record_scroll_event.py          # 滚轮独立录制
├── put_mouse_event.py              # 鼠标回放
├── put_keyboard.py                 # 键盘回放
├── put_scroll_event.py             # 滚轮回放
├── param/
│   ├── controller.json             # 窗口尺寸配置
│   └── frame_config.json           # 录制 / 回放参数
├── save/                           # 录制数据存放位置
├── util/img/                       # 图标资源（鼠标光标图等）
├── setting/                        # 系统辅助脚本（缩放倍率获取等）
├── mult_start_keyboard.bat         # 批量回放示例
└── note.md                         # 历史 TODO 与开发笔记
```

## 依赖说明

| 库 | 用途 |
|---|---|
| `pynput` | 监听鼠标移动 / 点击 / 滚轮事件 |
| `keyboard` | 监听全局键盘事件、模拟按键、热键检测 |
| `pyautogui` | 模拟鼠标移动、点击、滚轮回放 |
| `Pillow` | 加载鼠标光标图标 |
| `scipy` | 轨迹点 KD-Tree 邻近查询，用于悬停高亮 |
| `tkinter` | GUI（标准库自带） |

## 已知问题与改进方向

- Windows DPI 缩放需要手动在配置里写死 `window_scale`，自动获取（[setting/get_windows_scale.py](setting/get_windows_scale.py)）目前不可用
- 项目缺少 `requirements.txt` 和包结构，下一步将补齐
- 录制 / 回放脚本散在根目录，可考虑归并到 `recorder/` 与 `player/` 子包

## 备注

历史 TODO 与开发笔记已迁移至 [note.md](note.md)。
