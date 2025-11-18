# ezwifi / WiFi 密码辅助工具

> 声明：本项目仅用于合法、合规的网络连接测试与教育研究。请确保您对目标网络拥有授权，禁止用于任何未经许可的行为。

## 项目简介
- 提供 WiFi 网络扫描、连接与图形化操作界面，辅助在已知后 4 位的前提下尝试完整密码组合。
- 适配 Windows 平台，底层基于 `netsh wlan` 命令与 `tkinter` GUI。
- 已提供可执行文件 `dist/WiFiCracker.exe`，可直接运行；也可通过源码启动。

## 主要功能
- 扫描周边可用 WiFi 网络并显示信号强度（`wifi_scanner.py`）
- 生成并尝试密码组合，自动连接与状态轮询（`wifi_connector.py`）
- 图形界面选择网络、输入已知后 4 位、展示进度与日志（`gui_interface.py`）
- 日志记录到 `logs/` 目录，便于排查问题（`main.py`）

## 环境要求
- 操作系统：Windows 10/11
- Python：3.10+（如走源码运行）
- 需要具备管理员权限以保证 `netsh` 操作稳定（可通过 `run_as_admin.bat` 以管理员运行）

## 快速开始
### 方式一：运行可执行文件
- 双击 `dist/WiFiCracker.exe`
- 如遇权限提示，请右键以管理员运行

### 方式二：源码运行
- 在项目根目录执行：
  - `python main.py`
- 首次运行会在 `logs/` 下生成日志文件，控制台与日志采用 UTF-8 编码，支持中文输出

## 构建说明
- 项目包含自动化打包脚本 `build.py`，基于 PyInstaller 生成单文件可执行程序：
  - `python build.py`
- 打包完成后产物位于 `dist/WiFiCracker.exe`

## 使用步骤（GUI）
- 第 1 步：点击“刷新”并在下拉框中选择目标 WiFi
- 第 2 步：输入您已知的密码后 4 位数字（例如：1234）
- 第 3 步：点击“开始破解”，程序将遍历前 4 位（0000–9999）组合并尝试连接
- 过程中可随时“停止”，成功后可选择复制密码到剪贴板

## 目录结构
```
assets/            # 应用图标
build/             # 打包中间产物（自动生成）
dist/              # 可执行文件输出目录
logs/              # 运行日志
tests/             # 单元测试
WiFiCracker.spec   # PyInstaller 规格文件
audio.py           # （不存在示例，仅说明）
build.py           # 打包脚本
config.json        # 程序配置（如需）
main.py            # 程序入口
run_as_admin.bat   # 以管理员运行的批处理
wifi_connector.py  # 连接逻辑
wifi_scanner.py    # 扫描逻辑
gui_interface.py   # GUI 界面
使用说明.txt        # 补充说明
需求文档.md         # 需求描述
```

## 测试
- 使用 `unittest` 与 `unittest.mock` 对关键流程进行模拟测试：
  - 运行：`python -m unittest tests/test_wifi_connector.py`

## 合法合规与责任
- 仅在获得授权的网络上使用本工具
- 作者与贡献者不对任何不当使用承担责任

## AI 构建声明
- 本项目的打包构建流程由 AI 自动化脚本执行，包含图标生成、依赖安装与 PyInstaller 打包（`build.py`）。
- 当前仓库中的可执行文件与全部构建工作均由 AI 完成与产出。

## 许可证
- 未显式声明开源许可证，如需开放使用请补充 LICENSE 文件或在此处注明