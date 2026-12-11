#!/usr/bin/env bash
# ExamApp macOS 构建脚本
# 用法：
#   chmod +x build_macos.sh && ./build_macos.sh
#   PYTHON_BIN=python3.11 ./build_macos.sh          # 指定解释器
#   SKIP_RELEASE=1 ./build_macos.sh                 # 只构建，不组装发布包
# 输出：
#   dist/ExamApp.app                                # .app 应用包
#   dist/ExamApp-macos-YYYYMMDD.zip                 # 发布压缩包（除非 SKIP_RELEASE=1）
set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="ExamApp"
SRC="dealquestionBank_gui07.py"
BUNDLE_ID="com.workbuddy.examapp"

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
    # Homebrew 常见安装路径优先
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

PYTHON_BIN="$(detect_python)" || {
    warn "未找到带 tkinter 的 Python 解释器。"
    echo
    echo "macOS 自带 Python 通常不含 tkinter，建议通过 Homebrew 安装："
    echo "  brew install python-tk@3.11        # 或 python-tk@3.12"
    echo "  brew install python@3.11"
    echo "  PYTHON_BIN=/opt/homebrew/bin/python3.11 ./build_macos.sh"
    echo
    echo "如使用 pyenv / conda，请确保对应解释器的 tkinter 可用。"
    exit 1
}

PY_VER="$("$PYTHON_BIN" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
log "使用解释器：$PYTHON_BIN (Python $PY_VER)"

[ -f "$SRC" ] || fail "找不到源码文件：$SRC"

# ---------------------------------------------------------------------------
# 2. 检查 Xcode Command Line Tools（PyInstaller 打包 macOS 需要）
# ---------------------------------------------------------------------------
if ! xcode-select -p >/dev/null 2>&1; then
    warn "未检测到 Xcode Command Line Tools，正在触发安装（会弹出系统对话框）..."
    xcode-select --install || true
    echo "请完成安装后重新运行本脚本。"
    exit 1
fi
log "Xcode Command Line Tools 已就绪：$(xcode-select -p)"

# ---------------------------------------------------------------------------
# 3. 安装依赖
# ---------------------------------------------------------------------------
log "安装运行依赖与 PyInstaller ..."
"$PYTHON_BIN" -m pip install --upgrade pip
"$PYTHON_BIN" -m pip install -r requirements.txt pyinstaller

"$PYTHON_BIN" -c 'import pandas, openpyxl' >/dev/null 2>&1 \
    || fail "依赖安装失败：pandas / openpyxl 不可用"
"$PYTHON_BIN" -c 'import PyInstaller' >/dev/null 2>&1 \
    || fail "PyInstaller 安装失败"

# ---------------------------------------------------------------------------
# 4. 构建（onedir + windowed，生成 .app）
# ---------------------------------------------------------------------------
log "开始构建 macOS 应用包（onedir, windowed）..."
rm -rf "dist/$APP_NAME.app" "build" "$APP_NAME.spec"
"$PYTHON_BIN" -m PyInstaller \
    --noconfirm --clean --onedir --windowed \
    --osx-bundle-identifier "$BUNDLE_ID" \
    --name "$APP_NAME" \
    "$SRC"

# ---------------------------------------------------------------------------
# 5. 校验产物、去除隔离属性
# ---------------------------------------------------------------------------
[ -d "dist/$APP_NAME.app" ] || fail "构建产物缺失：dist/$APP_NAME.app"

# 本机构建的应用通常带有 quarantine 属性，去除后避免“无法验证开发者”提示
if command -v xattr >/dev/null 2>&1; then
    xattr -dr com.apple.quarantine "dist/$APP_NAME.app" 2>/dev/null || true
fi

SIZE="$(du -sh "dist/$APP_NAME.app" | awk '{print $1}')"
log "构建完成：dist/${APP_NAME}.app（大小 ${SIZE}）"
log "运行方式：open dist/$APP_NAME.app"

# ---------------------------------------------------------------------------
# 6. 组装发布包
# ---------------------------------------------------------------------------
if [ "${SKIP_RELEASE:-0}" = "1" ]; then
    log "已跳过发布包组装（SKIP_RELEASE=1）。"
else
    log "组装发布包 ..."
    "$PYTHON_BIN" make_release.py --platform macos
fi

log "全部完成。"
