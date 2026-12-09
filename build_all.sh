#!/usr/bin/env bash
# ExamApp 一键构建（Linux / macOS）
# 在本机构建当前平台并组装发布包；若三平台产物齐全则自动汇总为一个总包 zip。
#
# 真正的"一次构建三平台"需借助 GitHub Actions（本机 PyInstaller 不能跨平台编译）：
#   - 本机执行本脚本：构建并打包当前平台
#   - 推送 v* 标签触发 CI：三平台并行构建，自动汇总总包
#   - 下载 CI 的三平台 artifact 后：ARTIFACTS_DIR=<目录> ./build_all.sh 可离线汇总
#
# 用法：
#   chmod +x build_all.sh && ./build_all.sh
#   ARTIFACTS_DIR=/path/to/artifacts ./build_all.sh     # 收集 CI artifact 并汇总
#   SKIP_BUILD=1 ./build_all.sh                         # 跳过构建，仅打包/汇总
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
        Linux*)  PLATFORM=linux ;;
        Darwin*) PLATFORM=macos ;;
        *) return 1 ;;
    esac
}

if [ -n "${PLATFORM:-}" ]; then
    case "$PLATFORM" in
        linux|macos) ;;
        *) fail "PLATFORM 只能是 linux / macos（Windows 请用 build_all.bat），当前：$PLATFORM" ;;
    esac
else
    detect_platform || fail "不支持的系统：$(uname -s)，请用 PLATFORM= 显式指定"
fi
log "当前平台：$PLATFORM"

command -v "$PYTHON_BIN" >/dev/null 2>&1 || fail "Python 解释器不可用：$PYTHON_BIN"
[ -f make_release.py ] || fail "找不到 make_release.py"

# ---------------------------------------------------------------------------
# 2. 收集 CI artifact（可选）
# ---------------------------------------------------------------------------
COLLECT_ARGS=()
if [ -n "${ARTIFACTS_DIR:-}" ]; then
    [ -d "$ARTIFACTS_DIR" ] || fail "ARTIFACTS_DIR 目录不存在：$ARTIFACTS_DIR"
    log "收集 CI artifact：$ARTIFACTS_DIR"
    "$PYTHON_BIN" make_release.py --collect "$ARTIFACTS_DIR"
fi

# ---------------------------------------------------------------------------
# 3. 构建当前平台
# ---------------------------------------------------------------------------
if [ "${SKIP_BUILD:-0}" = "1" ]; then
    log "已跳过构建（SKIP_BUILD=1）。"
else
    case "$PLATFORM" in
        linux)
            chmod +x build_linux.sh
            SKIP_RELEASE=1 ./build_linux.sh
            ;;
        macos)
            chmod +x build_macos.sh
            SKIP_RELEASE=1 ./build_macos.sh
            ;;
    esac
fi

# ---------------------------------------------------------------------------
# 4. 组装当前平台发布包
# ---------------------------------------------------------------------------
log "组装 $PLATFORM 发布包 ..."
"$PYTHON_BIN" make_release.py --platform "$PLATFORM"

# ---------------------------------------------------------------------------
# 5. 尝试汇总三平台总包
# ---------------------------------------------------------------------------
log "尝试汇总三平台总包 ..."
if "$PYTHON_BIN" make_release.py --bundle; then
    DATE_TAG="$(date +%Y%m%d)"
    log "一键构建完成：dist/ExamApp-all-$DATE_TAG.zip（三平台总包）"
else
    warn "三平台产物尚未齐全，本次未生成总包。"
    warn "请在其他平台运行 build_all.sh / build_all.bat，或使用 GitHub Actions 一次构建三平台。"
fi

log "本平台发布包：dist/ExamApp-$PLATFORM-*.zip"
