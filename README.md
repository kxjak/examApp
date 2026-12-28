# ExamApp 题库处理工具（Windows / Linux / macOS）

基于优化版脚本 `dealquestionBank_gui09.py` 的多平台可执行程序打包目录。功能是把题库 txt 转换为
xlsx / csv / SQL，合并 SQL 到保存目录下的 `sql` 子目录，并把原始/去重合并 SQL 分别压缩为
带密码的 zip（AES-256）。

## 一、目录内容

| 文件 / 目录 | 用途 |
| --- | --- |
| `dealquestionBank_gui09.py` | 优化版源码（解析规则见本文件第五节） |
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
4. **目录**：二级目录为所属领域，三级目录为“数字.题型”或纯“题型”（如 `1.判断题` /
   `判断题`），两种写法都能解析出题型；题库文件为 txt，文件名符号转全角后与
   `dict_exam_type` 的值比对匹配。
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
9. **适用证书清洗**：值中只提取 A/a/B/b/C/c，不区分大小写并统一为大写数组；
   中文、数字、顿号、全角/半角逗号等其他字符一律剔除。例如 `A类,b证，C；D 1` 输出
   `["A","B","C"]`。案例题子题的 `certificate_type_code` 设为数据库 `NULL`（生成的 SQL 中为
   `NULL`）；案例题主题与非案例题仍按清洗后的 A/B/C JSON 数组写入。
10. **处理题目记录**：成功解析的题目（案例题含主题与成功子题）逐条写入
   `log/处理题目记录-YYYY-MM-DD.xlsx`，列头为题干、题型、题号、来源文件、所在行号；
   同时写入 `log/题库处理日志-YYYY-MM-DD.txt`。只记录，不改动解析结果。
11. **UTF-8 BOM 兼容**：题库 txt 以 `utf-8-sig` 读取并逐行剥离残留 `\ufeff`，
   避免带 BOM 文件首题（如案例题第一题）因行首多出 BOM 而误报「未以数字.开头」；
   合并 SQL 读取同样兼容 BOM。
12. **执行前清空存放目录**：GUI 与 `--no-gui` 处理前均先清空 `log/`、`csv/`、
   `xlsx/`、`genSql/`、`sql/` 五个输出子目录中的旧文件，避免历史结果重复混入；
   仅清空输出子目录，不触碰存放目录根下其他文件与题库源文件。
   `--merge-only` 不清空（需读取已有 `genSql/` 分片）。

## 六、界面参数

| 参数 | 说明 |
| --- | --- |
| 题库文件路径 | 根目录，下面按 `领域类型/(数字.)题型/考点文件名.txt` 组织，序号可省略 |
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

Linux / macOS 把 `ExamApp.exe` 换成对应程序路径；源码运行用 `python dealquestionBank_gui09.py ...`。

## 八、CI 构建排障记录（2026-12-09）

本节记录通过 GitHub Actions 构建三平台可执行文件时遇到的问题、根因与修复，供同类问题参考。

### 8.1 过程概览

标签推送会触发 `.github/workflows/build.yml`：三平台并行构建，再由 `bundle` 任务汇总为 `ExamApp-all-<日期>.zip`。当天共跑三轮：

| 轮次 | 标签 / run | 结果 | 的问题 |
| --- | --- | --- | --- |
| 1 | `v20261209` / 48260329693 | 部分失败 | Windows、macOS 构建后打包环节失败；仅产出 platform-linux |
| 2 | `v20261209-fix1` / 48263337213 | 部分失败 | 三平台均成功、总包已生成，但附加 GitHub Release 失败 |
| 3 | `v20261209-fix2` / 48264686314 | 全绿成功 | 4 个 job 全 success，Release 自动创建成功 |

> 注意：旧标签指向旧 commit，修复后必须打**新标签**才能触发新一轮构建，不能复用旧标签。

### 8.2 问题一：Windows 打包时中文输出崩溃

- **现象**：`Build (windows)` 失败在 `Assemble platform zip` 步骤，但日志显示 exe 已经 `Build complete!`。
- **报错**：
  ```
  File "make_release.py", line 84, in build_release
      print(f'发布目录：{release_dir}')
  UnicodeEncodeError: 'charmap' codec can't encode characters in position 0-4
  ```
- **根因**：GitHub 的 Windows runner 控制台默认编码为 cp1252，`make_release.py` 中多处 `print` 含中文（发布目录、压缩包、收集、总包等提示），一打印就抛异常。
- **修复**：在 `make_release.py` 导入区后统一重配标准流编码，一次性覆盖所有中文输出：
  ```python
  import sys
  for _stream in (sys.stdout, sys.stderr):
      if hasattr(_stream, 'reconfigure'):
          _stream.reconfigure(encoding='utf-8', errors='replace')
  ```
- **验证**：用 `PYTHONIOENCODING=cp1252 python make_release.py --help` 模拟 runner 环境，退出码 0、中文输出正常。

### 8.3 问题二：macOS 脚本变量与全角括号解析冲突

- **现象**：`Build (macos)` 失败在 `Build (macOS)` 步骤，但日志显示 `.app` 已 `Build complete!`。
- **报错**：
  ```
  ./build_macos.sh: line 113: SIZE\ufffd: unbound variable
  ```
- **根因**：脚本在 UTF-8 locale 下运行，`log "构建完成：...（大小 $SIZE）"` 中 `$SIZE` 后紧跟全角右括号 `）`，bash 将其字节并入变量名，导致变量未定义。同类隐患还存在于 `build_linux.sh` 第 92 行的 `$APP_NAME（` 与 `$SIZE）`。
- **修复**：所有「变量后紧跟非 ASCII 字符」处改为花括号界定：
  ```bash
  log "构建完成：dist/${APP_NAME}.app（大小 ${SIZE}）"
  log "构建完成：dist/${APP_NAME}/${APP_NAME}（目录大小 ${SIZE}）"
  ```
- **排查方法**：用正则扫描所有脚本中 `$变量` 后紧跟非 ASCII 字符的位置：
  ```python
  re.finditer(r'\$([A-Za-z_][A-Za-z0-9_]*)([\u0080-\uffff])', line)
  ```
  修复后应无残留；同时用 `bash -n` 校验语法、确认 `.sh` 仍为 LF 换行。

### 8.4 问题三：附加 GitHub Release 权限不足

- **现象**：轮次 2 中三平台全部成功、`ExamApp-all` 总包已生成，仅 `Bundle all platforms` 失败在 `Attach to GitHub Release (tags only)`。
- **报错**：
  ```
  GitHub release failed with status: 403
  {"message":"Resource not accessible by integration"}
  ```
- **根因**：workflow 未声明 `permissions`，`GITHUB_TOKEN` 默认只读，无权创建 Release。
- **修复**：在 `.github/workflows/build.yml` 顶层增加：
  ```yaml
  permissions:
    contents: write
  ```
  重新打标签触发后，Release 自动创建并附上总包。

### 8.5 查状态与排障的方法

- **用 API 而非网页**：GitHub Actions 网页（含 WebFetch）可能返回缓存的旧状态；用 `https://api.github.com/repos/kxjak/examApp/actions/runs/<id>` 查实时状态与结论。
- **绕过本机代理**：若本机代理对 github.com 返回 502，用 `urllib.request.build_opener(ProxyHandler({}))` 直连（直连实测 200）；推送脚本对应使用 `git -c http.proxy= -c https.proxy=`。
- **拉 job 日志**：`GET /actions/jobs/<job_id>/logs` 返回 302 跳转到 blob 存储。需带令牌认证、但**禁止跟随重定向**（否则 Authorization 头被带到 blob 导致 401），取到 `Location` 后不带认证头单独下载。
- **网络瞬断重试**：GitHub API 偶发 `RemoteDisconnected`，请求函数应带重试。
- **classic 令牌权限**：用 PAT 推送含 `.github/workflows/` 的提交，必须勾选 `workflow` scope（仅 `repo` 会被服务端拒绝）；classic 令牌前缀 `ghp_`，细粒度令牌前缀 `github_pat_`（其对应权限名为 `Workflows`，在 Repository permissions 中）。令牌用完应立即 Revoke。

### 8.6 最终结果

轮次 3（run 48264686314）全绿：Windows / Linux / macOS / Bundle 四个 job 全部 success，产出 4 个 artifact：

| 产物 | 大小 |
| --- | --- |
| `ExamApp-all` | 154.5 MB |
| `platform-windows` | 33.9 MB |
| `platform-linux` | 62.9 MB |
| `platform-macos` | 57.8 MB |

Release `v20261209-fix2` 附件 `ExamApp-all-20261209.zip`（154.4 MB）。总包内 Linux / macOS 可执行文件为自包含产物，拷贝到对应系统即可离线运行。
