# ArchiveMaster

`ArchiveMaster` 是一个基于 `Python + PyQt5` 的桌面批量解压工具，专注于 Windows 场景下的高效归档处理。
它支持常见压缩格式、分卷自动识别、自定义扩展名、可选删除源文件，以及实时日志与进度反馈。

![界面预览](images/main_window.png)

## Features

- 批量扫描工作目录中的归档文件
- 自动识别分卷主文件（如 `.part1.rar`、`.7z.001`、`.001`）
- 支持自定义扩展名（如 `datzip`、`.abc`）
- 支持解压到同名目录
- 支持解压后删除源文件与分卷文件
- 支持全局密码
- 支持 7-Zip 路径配置与可用性测试
- 实时日志输出与进度展示

## Tech Stack

- Python 3.9+
- PyQt5
- 7-Zip (`7z.exe`)
- PyInstaller

## Quick Start

### 1. Clone

```bash
git clone https://github.com/Burgess-T/ArchiveManager.git
cd ArchiveManager
```

### 2. Create Virtual Environment (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
pip install pyqt5 pyinstaller
```

### 4. Run

```powershell
python .\ArchiveManager.py
```

## Build EXE

项目内置打包脚本：`build.bat`、`build.ps1`

```powershell
.\build.bat
```

该流程会自动执行以下步骤：

1. 检查 `PyInstaller`
2. 打包为单文件 GUI 程序
3. 清理中间产物
4. 在项目根目录生成 `ArchiveManager.exe`

## Usage

1. 启动程序并确认 `7z.exe` 路径
2. 选择工作目录
3. 选择输出策略与清理策略
4. 如需密码，填写全局密码
5. 如需额外格式，填写自定义扩展名（逗号分隔）
6. 点击“开始解压”，在日志区观察结果

## Notes

- 依赖本机可用的 `7z.exe`
- 删除源文件为不可逆操作，请谨慎勾选
- 建议先在测试目录验证策略后再处理正式数据
- 本项目完全依赖 `AI`

## License

本项目遵循 MIT 协议。