#!/usr/bin/env bash
# ExamApp 一键打包（Linux / macOS / Windows-Git-Bash）
# 自动识别当前系统，构建应用并组装发布包。
#
# 用法：
#   chmod +x package_all.sh && ./package_all.sh
#   PYTHON_BIN=python3.11 ./package_all.sh           # 指定解释器
#   PLATFORM=linux ./package_all.sh                  # 强制指定平台
#   SKIP_BUILD=1 ./package_all.sh                    # 跳过构建，仅组装发布包
set -euo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-python3}"

log()  { printf '[INFO] %s\n' "$*"; }
warn() { printf '[WARN] %s\n' "$*" >&2; }
fail() { printf '[ERROR] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------------------
# 1. 识别平台
# ---------------------------------------------------------------------------
detect_platform() {
    case "$(uname -s)" in
        Linux*)                 PLATFORM=linux ;;
        Darwin*)                PLATFORM=macos ;;
        MINGW*|MSYS*|CYGWIN*)   PLATFORM=windows ;;
        *) return 1 ;;
    esac
}

if [ -n "${PLATFORM:-}" ]; then
    case "$PLATFORM" in
        linux|macos|windows) ;;
        *) fail "PLATFORM 只能是 linux / macos / windows，当前：$PLATFORM" ;;
    esac
else
    detect_platform || fail "不支持的系统：$(uname -s)，请用 PLATFORM= 显式指定"
fi
log "目标平台：$PLATFORM"

command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "Python 解释器不可用：$PYTHON_BIN"
[ -f make_release.py ] || fail "找不到 make_release.py"

# ---------------------------------------------------------------------------
# 2. 构建
# ---------------------------------------------------------------------------
if [ "${SKIP_BUILD:-0}" = "1" ]; then
    log "已跳过构建（SKIP_BUILD=1）。"
else
    case "$PLATFORM" in
        linux)
            [ -f build_linux.sh ] || fail "找不到 build_linux.sh"
            chmod +x build_linux.sh
            SKIP_RELEASE=1 ./build_linux.sh
            ;;
        macos)
            [ -f build_macos.sh ] || fail "找不到 build_macos.sh"
            chmod +x build_macos.sh
            SKIP_RELEASE=1 ./build_macos.sh
            ;;
        windows)
            warn "Windows 请在 CMD / PowerShell 中运行 package_all.bat，或使用 Git Bash 调用 build_windows.bat。"
            [ -f build_windows.bat ] || fail "找不到 build_windows.bat"
            ./build_windows.bat
            ;;
    esac
fi

# ---------------------------------------------------------------------------
# 3. 组装发布包
# ---------------------------------------------------------------------------
log "组装 $PLATFORM 发布包 ..."
"$PYTHON_BIN" make_release.py --platform "$PLATFORM"

DATE_TAG="$(date +%Y%m%d)"
log "全部完成："
log "  发布目录：release/ExamApp-$PLATFORM/"
log "  压缩包：  dist/ExamApp-$PLATFORM-$DATE_TAG.zip"
