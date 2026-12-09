# ExamApp 题库处理工具（Windows / Linux / macOS）

基于优化版脚本 `dealquestionBank_gui06.py` 的多平台可执行程序打包目录。功能是把题库 txt 转换为
xlsx / csv / SQL，合并 SQL 到保存目录下的 `sql` 子目录，并把原始/去重合并 SQL 分别压缩为
带密码的 zip（AES-256）。

## 一、目录内容

| 文件 / 目录 | 用途 |
| --- | --- |
| `dealquestionBank_gui06.py` | 优化版源码（解析规则见本文件第五节） |
| `requirements.txt` | 运行依赖（pandas、openpyxl、pyzipper） |
| `build_windows.bat` | Windows 打包脚本 → `dist/ExamApp.exe` |
| `build_linux.sh` | Linux 打包脚本 → `dist/ExamApp/ExamApp` |
| `build_macos.sh` | macOS 打包脚本 → `dist/ExamApp.app` |
| `build_all.bat` / `build_all.sh` | 一键构建当前平台并尝试汇总三平台总包 |
| `package_all.bat` / `package_all.sh` | 单平台一键打包（构建 + 组装发布包） |
| `make_release.py` | 组装发布目录、平台 zip 与三平台总包 |
| `run_windows.bat` / `run_linux.sh` / `run_macos.command` | 源码启动脚本 |
| `.github/workflows/build.yml` | GitHub Actions 三平台并行构建 + 一次出总包 |
| `dist/` | 构建输出与发布压缩包 |
| `release/` | 组装好的发布目录 |

## 二、快速开始

### 方式 A：直接运行已打包程序

若 `dist/` 下已有对应平台的产物：

```bat
rem Windows
dist\ExamApp.exe
```

```bash
# Linux
chmod +x dist/ExamApp/ExamApp && ./dist/ExamApp/ExamApp

# macOS
open dist/ExamApp.app
```

### 方式 B：从源码运行（无需打包）

```bat
rem Windows
run_windows.bat
```

```bash
# Linux
chmod +x run_linux.sh && ./run_linux.sh

# macOS
chmod +x run_macos.command && ./run_macos.command
```

脚本会自动创建 `.venv`、安装依赖并启动界面。要求系统 Python 自带 tkinter（Windows 脚本会
自动寻找带 tkinter 的 `C:\Python311\python.exe` 等）。

## 三、打包成可执行文件

PyInstaller 不能跨系统编译，**必须在目标系统上分别构建**。

### Windows

双击 `build_windows.bat`，输出 `dist\ExamApp.exe`（单文件，双击即可运行）。

### Linux

```bash
chmod +x build_linux.sh && ./build_linux.sh
```

脚本会自动完成：探测带 tkinter 的 Python（`PYTHON_BIN` 可指定）→ 安装 pandas/openpyxl 与
PyInstaller → onedir 构建 → 校验产物并修正可执行权限 → 组装发布包。输出：

- `dist/ExamApp/ExamApp`（运行：`./dist/ExamApp/ExamApp`）
- `dist/ExamApp-linux-YYYYMMDD.zip` 与 `release/ExamApp-linux/`

若缺少 tkinter，脚本会按发行版给出安装命令：

```bash
# Ubuntu / Debian
sudo apt-get update && sudo apt-get install -y python3-tk python3-pip
# RHEL / CentOS / Fedora
sudo dnf install -y python3-tkinter python3-pip
# Arch / Manjaro
sudo pacman -S tk python-pip
# Alpine
sudo apk add python3-tkinter py3-pip
```

显式指定解释器：`PYTHON_BIN=python3.11 ./build_linux.sh`；只构建不打包：`SKIP_RELEASE=1 ./build_linux.sh`。

### macOS

```bash
chmod +x build_macos.sh && ./build_macos.sh
```

脚本会自动完成：探测带 tkinter 的 Python（含 `/opt/homebrew/bin/python3` 等 Homebrew 路径）→
检查 Xcode Command Line Tools → 安装依赖 → onedir + windowed 构建（带 bundle identifier
`com.workbuddy.examapp`）→ 校验 `.app` 并移除 quarantine 属性 → 组装发布包。输出：

- `dist/ExamApp.app`（运行：`open dist/ExamApp.app`）
- `dist/ExamApp-macos-YYYYMMDD.zip` 与 `release/ExamApp-macos/`

环境准备：

```bash
brew install python-tk@3.11        # 或 python-tk@3.12
xcode-select --install             # 若尚未安装 Xcode Command Line Tools
```

显式指定解释器：`PYTHON_BIN=/opt/homebrew/bin/python3.11 ./build_macos.sh`；只构建不打包：
`SKIP_RELEASE=1 ./build_macos.sh`。若手动构建后出现“无法验证开发者”，脚本已自动执行
`xattr -dr com.apple.quarantine dist/ExamApp.app`，也可自行重试该命令。

### 一键打包（单平台）

```bat
rem Windows
package_all.bat
```

```bash
# Linux / macOS
chmod +x package_all.sh && ./package_all.sh
```

`package_all.sh` 会按 `uname` 自动识别平台（Linux/macOS，Git Bash 下识别为 Windows），
先构建再组装发布包，同样支持 `PYTHON_BIN=`、`PLATFORM=` 和 `SKIP_BUILD=1` 环境变量。

完成后生成：

- `release/ExamApp-<平台>/`：完整发布目录（含应用本体、运行脚本、源码、说明）
- `dist/ExamApp-<平台>-<日期>.zip`：可直接分发的压缩包

手动组装发布包：

```bash
python make_release.py --platform windows   # 或 linux / macos / all
```

## 四、一键构建三平台、一次出总包

PyInstaller 不能跨平台编译，本机一键脚本会构建**当前平台**；当三平台 zip 齐全时
自动汇总为一个总包 `dist/ExamApp-all-<日期>.zip`（内含三个平台 zip）。

### 真正的三平台一次构建：GitHub Actions（推荐）

提交 `v*` 标签或在 Actions 页面手动触发 **`Build ExamApp All-in-One`** 工作流：

1. `build` 任务在 windows-latest / ubuntu-latest / macos-latest 上并行构建，各自产出平台 zip；
2. `bundle` 任务下载全部平台 zip，收集并汇总；
3. 最终产出**一个** `ExamApp-all-<日期>.zip`，包含 windows / linux / macOS 三个平台包；
4. 手动触发时作为 artifact `ExamApp-all` 提供；`v*` 标签触发时自动附加到 GitHub Release。

下载 `ExamApp-all-*.zip` 后解压，把三个平台 zip 分别发给对应系统的用户即可。

### 本机一键脚本

```bat
rem Windows
build_all.bat
```

```bash
# Linux / macOS
chmod +x build_all.sh && ./build_all.sh
```

脚本会构建当前平台、组装平台 zip，并尝试汇总总包；若缺少其他平台产物会给出提示，
不会误报成功。支持的环境变量：

| 变量 | 说明 |
| --- | --- |
| `PYTHON_BIN` | 指定带 tkinter 的 Python |
| `SKIP_BUILD=1` | 跳过构建，仅打包/汇总 |
| `ARTIFACTS_DIR=<目录>` | 从 CI 下载的 artifact 目录收集平台 zip 后再汇总 |
| `PLATFORM` | `build_all.sh` 中强制指定 linux / macos |

从 CI 下载三平台 artifact 后离线汇总：

```bash
# 假设三个 platform-* artifact 解压到 artifacts/ 目录
ARTIFACTS_DIR=artifacts ./build_all.sh
# 或仅汇总：
python make_release.py --collect artifacts --bundle
```

总包相关命令：

```bash
python make_release.py --bundle                 # 三平台齐全时生成总包
python make_release.py --bundle --allow-partial # 允许缺平台也生成总包
python make_release.py --collect artifacts      # 从目录收集平台 zip 到 dist/
```

## 五、解析规则（优化版）

1. **非案例题**：题目之间以空白行分隔；题干为“数字.”之后到第一个“适用证书”行之前；
   适用证书取最后一个“适用证书”行冒号后到“试题难度”行前；选项为最后一个“试题难度”
   行后到第一个“正确答案”行前；难度取最后一个“试题难度”行冒号后；答案取第一个
   “正确答案”行冒号后。
2. **案例题**：主题目之间以空白行分隔；主题干为数字点之后到第一个“适用证书”行之前；
   子题从“试题难度”行后开始、以“正确答案”行结束；子题干行之后到“正确答案”行之前为选项；
   子题通过 `parent_node_id` 关联主题目。
3. **选项**：每行一条，格式为“大写字母.选项描述”，字母为选项标签并与正确答案对应。
4. **目录**：二级目录为所属领域，三级目录为“数字.题型”，题库文件为 txt；文件名符号转
   全角后与 `dict_exam_type` 的值比对匹配。
5. **日志**：按领域、题型统计成功/失败/总数；失败记录题号（题干数字部分）、题干、开始行，
   并写入 `题库处理日志-YYYY-MM-DD.txt`。案例题子题单独容错，失败子题记录子题号、
   所在行、题干。
6. **同题记录**（基于题库文件，在解析阶段判定）：同领域、同题型、题干完全相同判为同题；
   案例题子题按推断出的题型（判断题/单选题/多选题）与子题题干判断，且只在同一个案例题
   内部比对，同题干不同题型或跨案例题都不算同题。重复题在解析题库 txt 时即被剔除，
   不进入去重数据，原始文件仍保留全部题目；案例主题重复时其下属子题一并剔除。
   重复题目写入 `log/同题记录明细-YYYY-MM-DD.xlsx`，列头为：所属领域、题型、题目来源的文件、
   主题号、主题题干、主题目所在行号、子题号、子题题干、子题目所在行号；同题详情（保留/剔除、
   来源文件与行号）同步写入 `log/题库处理日志-YYYY-MM-DD.txt`。
7. **加密压缩包**：原始合并 SQL 与去重合并 SQL 各生成一个带密码的 zip，均存入 `sql/`，
   文件名与 SQL 同名（扩展名改为 .zip），采用 AES-256 加密，解压必须输入密码。
   密码由界面「压缩包密码」输入框或 `--zip_password` 参数提供；密码留空则不生成压缩包。
8. **选项数校验异常记录**（只记录异常题）：非案例题校验单选 4、多选 5、判断 2 个选项；
   案例题校验子题数应为 4、子题型仅判断题/单选题（判断 2、单选 4 个选项）。
   明细写入 `log/选项数校验异常-YYYY-MM-DD.xlsx`（非案例题、案例题两个 sheet），
   逐条异常同步写入 `log/题库处理日志-YYYY-MM-DD.txt`；校验只读不改解析与输出。

## 六、界面参数

| 参数 | 说明 |
| --- | --- |
| 题库文件路径 | 根目录，下面按 `领域类型/数字.题型/考点文件名.txt` 组织 |
| 保存路径 | xlsx / csv / sql 输出目录；留空则与题库文件路径相同 |
| 领域类型 | 多个用英文逗号分隔，如 `公路,水运` |
| 题库类型 | `判断题,单选题,多选题,案例题`，多个用英文逗号分隔 |
| 起始编号 / 起始题号 | 题目 id 起始值与兼容参数（实际题号取题干数字部分） |
| 题库表名 | 生成 SQL 时使用的表名 |
| 分块大小 | 每个 SQL 文件包含的记录数上限 |
| 压缩包密码 | 合并 SQL 生成加密 zip 的密码；留空则不生成压缩包 |

## 七、命令行（可选）

```bash
# 完整处理
ExamApp.exe --no-gui --file_path_read <题库目录> --domain_names 公路,水运 \
  --question_types 判断题,单选题,多选题,案例题 --file_path_save <保存目录> \
  --zip_password <压缩包密码>

# 只合并 SQL（同时生成带密码压缩包）
ExamApp.exe --merge-only --file_path_save <保存目录> --zip_password <压缩包密码>
```

Linux / macOS 把 `ExamApp.exe` 换成对应程序路径；源码运行用 `python dealquestionBank_gui06.py ...`。
