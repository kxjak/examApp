#!/usr/bin/env bash
# ExamApp Linux 源码启动脚本
# 优先运行已打包程序；否则自动创建虚拟环境、安装依赖并以源码启动。
# 用法：
#   chmod +x run_linux.sh && ./run_linux.sh
#   PYTHON_BIN=python3.11 ./run_linux.sh
set -euo pipefail
cd "$(dirname "$0")"

log()  { printf '[INFO] %s\n' "$*"; }
fail() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1. 优先运行已构建的可执行文件
# ---------------------------------------------------------------------------
if [ -x "dist/ExamApp/ExamApp" ]; then
    log "运行已打包程序：dist/ExamApp/ExamApp"
    exec ./dist/ExamApp/ExamApp "$@"
fi

# ---------------------------------------------------------------------------
# 2. 选择可用 Python（源码运行也需要 tkinter）
# ---------------------------------------------------------------------------
detect_python() {
    local candidate
    local -a candidates=()
    [ -n "${PYTHON_BIN:-}" ] && candidates+=("$PYTHON_BIN")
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

BASE_PY="$(detect_python)" || {
    echo "[ERROR] 未找到带 tkinter 的 Python。请安装 python3-tk："
    echo "  Ubuntu/Debian: sudo apt-get install -y python3-tk python3-pip"
    echo "  RHEL/CentOS  : sudo dnf install -y python3-tkinter python3-pip"
    exit 1
}
log "使用解释器：$BASE_PY"

# ---------------------------------------------------------------------------
# 3. 准备虚拟环境并启动
# ---------------------------------------------------------------------------
if [ ! -d .venv ]; then
    log "创建虚拟环境 .venv ..."
    "$BASE_PY" -m venv .venv || fail "虚拟环境创建失败，请确认已安装 python3-venv"
fi

VENV_PY=".venv/bin/python"
[ -x "$VENV_PY" ] || fail "虚拟环境解释器不可用：$VENV_PY"

log "安装依赖 ..."
"$VENV_PY" -m pip install --upgrade pip >/dev/null
"$VENV_PY" -m pip install -r requirements.txt

log "启动源码程序 ..."
exec "$VENV_PY" dealquestionBank_gui07.py "$@"
