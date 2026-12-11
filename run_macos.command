#!/usr/bin/env bash
# ExamApp macOS 源码启动脚本
# 优先运行已打包的 .app；否则自动创建虚拟环境、安装依赖并以源码启动。
# 双击运行（需 chmod +x run_macos.command），或终端执行 ./run_macos.command
# 用法：
#   chmod +x run_macos.command && ./run_macos.command
#   PYTHON_BIN=/opt/homebrew/bin/python3.11 ./run_macos.command
set -euo pipefail
cd "$(dirname "$0")"

log()  { printf '[INFO] %s\n' "$*"; }
fail() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1. 优先运行已打包的 .app
# ---------------------------------------------------------------------------
if [ -d "dist/ExamApp.app" ]; then
    log "运行已打包程序：dist/ExamApp.app"
    if command -v xattr >/dev/null 2>&1; then
        xattr -dr com.apple.quarantine "dist/ExamApp.app" 2>/dev/null || true
    fi
    open dist/ExamApp.app
    exit 0
fi

# ---------------------------------------------------------------------------
# 2. 选择带 tkinter 的 Python
# ---------------------------------------------------------------------------
detect_python() {
    local candidate
    local -a candidates=()
    [ -n "${PYTHON_BIN:-}" ] && candidates+=("$PYTHON_BIN")
    candidates+=(
        python3 python3.12 python3.11 python3.10 python
        /opt/homebrew/bin/python3 /usr/local/bin/python3
    )

    for candidate in "${candidates[@]}"; do
        if [ "${candidate#/}" != "$candidate" ]; then
            [ -x "$candidate" ] || continue
        else
            command -v "$candidate" >/dev/null 2>&1 || continue
        fi
        if "$candidate" -c 'import tkinter' >/dev/null 2>&1; then
            printf '%s' "$candidate"
            return 0
        fi
    done
    return 1
}

BASE_PY="$(detect_python)" || {
    echo "[ERROR] 未找到带 tkinter 的 Python。建议："
    echo "  brew install python-tk@3.11"
    echo "  PYTHON_BIN=/opt/homebrew/bin/python3.11 ./run_macos.command"
    exit 1
}
log "使用解释器：$BASE_PY"

# ---------------------------------------------------------------------------
# 3. 准备虚拟环境并启动
# ---------------------------------------------------------------------------
if [ ! -d .venv ]; then
    log "创建虚拟环境 .venv ..."
    "$BASE_PY" -m venv .venv || fail "虚拟环境创建失败"
fi

VENV_PY=".venv/bin/python"
[ -x "$VENV_PY" ] || fail "虚拟环境解释器不可用：$VENV_PY"

log "安装依赖 ..."
"$VENV_PY" -m pip install --upgrade pip >/dev/null
"$VENV_PY" -m pip install -r requirements.txt

log "启动源码程序 ..."
exec "$VENV_PY" dealquestionBank_gui07.py "$@"
