# MsdialWorkbench-zh-CN

面向 **MS-DIAL 5**（GUI 与 CLI）及 **MS-FINDER**（GUI 与 CLI）的开源**简体中文汉化脚本、质谱专业术语词典与 GitHub Actions 自动构建流水线**。

- 上游官方仓库：[`systemsomicslab/MsdialWorkbench`](https://github.com/systemsomicslab/MsdialWorkbench)
- 默认固定上游版本见 [`upstream.json`](./upstream.json)（可在命令行或 `workflow_dispatch` 中指定任意 commit / tag / branch）
- 本仓库仅托管汉化脚本、词典与 CI 工作流，不包含上游源码或大体积二进制文件。

## 汉化覆盖范围

| 模块 | 覆盖范围 | 词典文件 | 词条数（100% 汉化） |
| --- | --- | --- | --- |
| `msdial-gui` | MS-DIAL 5 桌面 GUI (`MsdialGuiApp` XAML + C# UI 槽位) | `glossary/msdial_gui.zh-CN.json` | 1,265 |
| `msfinder-gui` | MS-FINDER 桌面 GUI (`MSFINDER` + `MassSpectrogramMsfinder`) | `glossary/msfinder_gui.zh-CN.json` | 468 |
| `msdial-cli` | MS-DIAL 5 命令行版 (`MSDIALCUI` 帮助/选项/日志提示) | `glossary/msdial_cli.zh-CN.json` | 114 |
| `msfinder-cli` | MS-FINDER 命令行版 (`MsfinderConsoleApp` 用法/日志提示，并自动补丁支持 `.NET 8`) | `glossary/msfinder_cli.zh-CN.json` | 50 |

## 汉化原则与安全保护

1. **纯中文界面 + 保留专业核心缩写**：保留 `m/z`、`RT`、`RI`、`CCS`、`MS1`、`MS2`、`MS/MS`、`LC-MS`、`GC-MS`、`DDA`、`DIA`、`SWATH`、`AIF`、`SMILES`、`InChIKey`、`FSEA`、`MINEs` 等通用术语与化学符号，核心术语对照见 `glossary/terminology.json`。
2. **零破坏性替换**：
   - 不改动 `method.txt` / `MSFINDER.INI` 键名、导出表头、CLI 子命令/选项名（如 `lcms`、`-i`、`-o`、`-m`、`--acquisitiontype`、`predict`、`mssearch`）以及 `--version` 输出格式；
   - 自动保护 `SelectedValuePath="Content"` / `"Text"` 的 `ComboBoxItem` 与 C# 中直接比对的字符串常量；
   - 文件对话框 `Filter` 仅翻译 `|` 前的描述文案，绝不修改 `*.msp;*.mat` 等过滤模式；
   - 所有被修改的 `.xaml` / `.cs` 文件均以 **UTF-8 with BOM (`utf-8-sig`)** 写回，确保 Windows `.NET Framework 4.7.2/4.8` 编译中文不乱码。

## 本地使用汉化脚本

```bash
# 1. 克隆上游源码
git clone --depth 1 https://github.com/systemsomicslab/MsdialWorkbench.git upstream

# 2. （可选）重新提取最新词条（保留已有译文）
python3 scripts/extract_strings.py --source upstream --target all

# 3. 应用简体中文汉化补丁（默认同时为 MsfinderConsoleAppCore 添加 net8.0 目标框架）
python3 scripts/apply_l10n.py --source upstream --target all --stats

# 4. 校验词典占位符、XML 合法性与 UTF-8 BOM 编码
python3 scripts/validate_l10n.py --source upstream --target all
```

## GitHub Actions 自动编译

本仓库的 `.github/workflows/build-zh-cn.yml` 提供 4 个并行构建任务：
- `MSDIAL5-GUI-zh-CN-win-x64`（`windows-latest`，`.NET Framework 4.8` WPF）
- `MSFINDER-GUI-zh-CN-win-x64`（`windows-latest`，`.NET Framework 4.7.2` WPF+WinForms，附带 `CytoscapeLocal/`）
- `MSDIAL5-CLI-zh-CN-linux-x64`（`ubuntu-latest`，`.NET 8` 原生 Linux 自包含）
- `MSFINDER-CLI-zh-CN-linux-x64`（`ubuntu-latest`，`.NET 8` 原生 Linux 自包含）

在 GitHub Actions 页面点击对应运行记录即可下载成品压缩包。

## 在 Linux 上运行

### 0. 轻量级中文网页命令工作台（推荐）

只需填表单与点选路径，网页端会自动 1:1 转换为精确的 `MSDIALCUI` / `MsfinderConsoleApp` CLI 命令（含可视化 `method.txt` / `MSFINDER.INI` 编辑器），支持**一键复制命令**、**导出 `.sh` 脚本**、**方法校验 (`validate`)** 以及**直接运行并实时流式查看终端输出**：

```bash
python3 webui/app.py
# 默认监听 http://127.0.0.1:8765（可通过 PORT=8766 修改端口）
```

> 依赖极简：仅需 `flask` 与 Python 标准库，监听本地回环地址 `127.0.0.1`，且仅允许调用配置中的 `MSDIALCUI` / `MsfinderConsoleApp`（无 `shell=True`）。

### 1. 原生 Linux 命令行版（直接运行）

```bash
chmod +x ./MSDIALCUI ./MsfinderConsoleApp
./MSDIALCUI --help
./MSDIALCUI lcms --help
./MSDIALCUI --version
./MsfinderConsoleApp
```

### 2. 通过 Wine 运行汉化桌面 GUI

```bash
# 安装 Wine 与 winetricks
sudo apt update && sudo apt install -y wine winetricks

# 初始化 64 位 Wine 前缀、安装 dotnet48 并配置本机中文字体映射
bash scripts/setup_wine_zh.sh

# 启动 GUI
WINEPREFIX="$HOME/.wine-msdial-zh" LANG=zh_CN.UTF-8 wine /path/to/MSDIAL.exe
WINEPREFIX="$HOME/.wine-msdial-zh" LANG=zh_CN.UTF-8 wine /path/to/MSFINDER.exe
```

## 重要提示：数据路径请使用纯英文

虽然汉化版界面与软件存放目录支持中文，但 MS-DIAL / MS-FINDER 底层部分质谱解析与依赖库对**数据文件路径中的中文或全角字符**较为敏感。分析实际质谱数据时，**强烈建议原始数据、方法文件、谱库和输出目录使用纯英文路径**，以避免读取失败或异常报错。

## 许可证

本仓库中的汉化脚本、词典与工作流遵循 [MIT License](./LICENSE)。上游软件 `systemsomicslab/MsdialWorkbench` 遵循其自身的 LGPL 许可协议。
