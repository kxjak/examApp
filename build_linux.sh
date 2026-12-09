#!/usr/bin/env bash
# ExamApp Linux 构建脚本
# 用法：
#   chmod +x build_linux.sh && ./build_linux.sh
#   PYTHON_BIN=python3.11 ./build_linux.sh          # 指定解释器
#   SKIP_RELEASE=1 ./build_linux.sh                 # 只构建，不组装发布包
# 输出：
#   dist/ExamApp/ExamApp                            # onedir 可执行目录
#   dist/ExamApp-linux-YYYYMMDD.zip                 # 发布压缩包（除非 SKIP_RELEASE=1）
set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="ExamApp"
SRC="dealquestionBank_gui06.py"

log()  { printf '[INFO] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
fail() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1. 选择带 tkinter 的 Python 解释器
# ---------------------------------------------------------------------------
detect_python() {
    local candidate
    local -a candidates=()

    if [ -n "${PYTHON_BIN:-}" ]; then
        candidates+=("$PYTHON_BIN")
    fi
    candidates+=(python3 python3.12 python3.11 python3.10 python)

    for candidate in "${candidates[@]}"; do
        command -v "$candidate" >/dev/null 2>&1 || continue
        if "$candidate" -c 'import tkinter' >/dev/null 2>&1; then
            printf '%s' "$candidate"
            return 0
        fi
    done
    return 1
}

PYTHON_BIN="$(detect_python)" || {
    warn "未找到带 tkinter 的 Python 解释器。"
    echo
    echo "请先安装 tkinter（tk）："
    echo "  Ubuntu / Debian : sudo apt-get update && sudo apt-get install -y python3-tk python3-pip"
    echo "  RHEL / CentOS   : sudo dnf install -y python3-tkinter python3-pip"
    echo "  Fedora          : sudo dnf install -y python3-tkinter python3-pip"
    echo "  Arch / Manjaro  : sudo pacman -S tk python-pip"
    echo "  Alpine          : sudo apk add python3-tkinter py3-pip"
    echo
    echo "如已安装但仍在虚拟环境中，可显式指定：PYTHON_BIN=/usr/bin/python3 ./build_linux.sh"
    exit 1
}

PY_VER="$("$PYTHON_BIN" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
log "使用解释器：$PYTHON_BIN (Python $PY_VER)"

[ -f "$SRC" ] || fail "找不到源码文件：$SRC"

# ---------------------------------------------------------------------------
# 2. 安装依赖
# ---------------------------------------------------------------------------
log "安装运行依赖与 PyInstaller ..."
"$PYTHON_BIN" -m pip install --upgrade pip
"$PYTHON_BIN" -m pip install -r requirements.txt pyinstaller

"$PYTHON_BIN" -c 'import pandas, openpyxl' >/dev/null 2>&1 \
    || fail "依赖安装失败：pandas / openpyxl 不可用"
"$PYTHON_BIN" -c 'import PyInstaller' >/dev/null 2>&1 \
    || fail "PyInstaller 安装失败"

# ---------------------------------------------------------------------------
# 3. 构建（onedir 便于分发，避免单文件解压开销）
# ---------------------------------------------------------------------------
log "开始构建 Linux 程序（onedir）..."
rm -rf "dist/$APP_NAME" "build" "$APP_NAME.spec"
"$PYTHON_BIN" -m PyInstaller \
    --noconfirm --clean --onedir \
    --name "$APP_NAME" \
    "$SRC"

# ---------------------------------------------------------------------------
# 4. 校验产物并修正权限
# ---------------------------------------------------------------------------
if [ ! -x "dist/$APP_NAME/$APP_NAME" ]; then
    [ -f "dist/$APP_NAME/$APP_NAME" ] || fail "构建产物缺失：dist/$APP_NAME/$APP_NAME"
    chmod +x "dist/$APP_NAME/$APP_NAME"
fi

SIZE="$(du -sh "dist/$APP_NAME" | awk '{print $1}')"
log "构建完成：dist/${APP_NAME}/${APP_NAME}（目录大小 ${SIZE}）"
log "运行方式：./dist/$APP_NAME/$APP_NAME"

# ---------------------------------------------------------------------------
# 5. 组装发布包
# ---------------------------------------------------------------------------
if [ "${SKIP_RELEASE:-0}" = "1" ]; then
    log "已跳过发布包组装（SKIP_RELEASE=1）。"
else
    log "组装发布包 ..."
    "$PYTHON_BIN" make_release.py --platform linux
fi

log "全部完成。"
