"""组装可分发目录：应用本体 + 运行脚本 + 源码 + 说明，并打包为 zip。

用法：
    python make_release.py --platform windows|linux|macos|all
    python make_release.py --bundle                     # 汇总已有三平台 zip 为一个总包
    python make_release.py --platform all --bundle      # 组装全部并汇总（一键出总包）
    python make_release.py --collect <目录> --bundle    # 从 CI 下载的 artifact 中收集并汇总

输出：
    release/ExamApp-<平台>/               完整发布目录
    dist/ExamApp-<平台>-<日期>.zip        平台压缩包
    dist/ExamApp-all-<日期>.zip           三平台总包（--bundle）
"""
import argparse
import datetime
import glob
import os
import shutil
import sys
import zipfile

# GitHub 的 Windows runner 控制台默认 cp1252，打印中文会抛 UnicodeEncodeError。
# 强制 stdout/stderr 使用 UTF-8，保证跨平台日志输出一致。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, 'reconfigure'):
        _stream.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))

APP_NAME = 'ExamApp'

PLATFORM_ARTIFACTS = {
    'windows': [('dist/ExamApp.exe', 'ExamApp.exe')],
    'linux': [('dist/ExamApp', 'ExamApp')],
    'macos': [('dist/ExamApp.app', 'ExamApp.app')],
}

COMMON_FILES = [
    'dealquestionBank_gui07.py',
    'requirements.txt',
    'README.md',
    'run_windows.bat',
    'run_linux.sh',
    'run_macos.command',
    'build_windows.bat',
    'build_linux.sh',
    'build_macos.sh',
    'package_all.bat',
    'package_all.sh',
    'build_all.bat',
    'build_all.sh',
    'make_release.py',
]


def copy_into(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    elif os.path.isfile(src):
        os.makedirs(os.path.dirname(dst) or '.', exist_ok=True)
        shutil.copy2(src, dst)
    else:
        raise FileNotFoundError(src)


def build_release(platform, date):
    """组装某平台的发布目录与 zip。"""
    release_dir = os.path.join(HERE, 'release', f'{APP_NAME}-{platform}')
    if os.path.isdir(release_dir):
        shutil.rmtree(release_dir)
    os.makedirs(release_dir, exist_ok=True)

    for name in COMMON_FILES:
        src = os.path.join(HERE, name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(release_dir, name))

    for src_rel, dst_name in PLATFORM_ARTIFACTS[platform]:
        copy_into(os.path.join(HERE, src_rel), os.path.join(release_dir, dst_name))

    zip_name = f'{APP_NAME}-{platform}-{date}.zip'
    zip_path = os.path.join(HERE, 'dist', zip_name)
    os.makedirs(os.path.dirname(zip_path), exist_ok=True)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as archive:
        parent = os.path.dirname(release_dir)
        for root, _dirs, files in os.walk(release_dir):
            for name in files:
                path = os.path.join(root, name)
                archive.write(path, os.path.relpath(path, parent))

    print(f'发布目录：{release_dir}')
    print(f'压缩包：{zip_path}')
    return release_dir, zip_path


def collect_artifacts(src_dir):
    """从目录（通常是 CI 下载的 artifact）递归收集平台 zip 到 dist/。"""
    src_dir = os.path.abspath(src_dir)
    if not os.path.isdir(src_dir):
        raise FileNotFoundError(src_dir)
    dist_dir = os.path.join(HERE, 'dist')
    os.makedirs(dist_dir, exist_ok=True)

    copied = 0
    pattern = os.path.join(src_dir, '**', f'{APP_NAME}-*-*.zip')
    for path in glob.glob(pattern, recursive=True):
        name = os.path.basename(path)
        parts = name.replace('.zip', '').split('-')
        # 形如 ExamApp-windows-20261130.zip / ExamApp-all-20261130.zip
        if len(parts) >= 3 and parts[1] in list(PLATFORM_ARTIFACTS) + ['all']:
            dst = os.path.join(dist_dir, name)
            if os.path.abspath(path) != os.path.abspath(dst):
                shutil.copy2(path, dst)
                print(f'收集：{path} -> {dst}')
                copied += 1
    print(f'共收集 {copied} 个平台 zip。')
    return copied


def build_bundle(date, require_all=True):
    """把三平台 zip 汇总为一个总包 dist/ExamApp-all-<日期>.zip。"""
    dist_dir = os.path.join(HERE, 'dist')
    zips = {}
    for platform in PLATFORM_ARTIFACTS:
        matches = sorted(glob.glob(os.path.join(dist_dir, f'{APP_NAME}-{platform}-*.zip')))
        if matches:
            zips[platform] = matches[-1]

    missing = [p for p in PLATFORM_ARTIFACTS if p not in zips]
    if missing:
        msg = f'缺少平台产物：{", ".join(missing)}'
        if require_all:
            print(f'[跳过总包] {msg}。请先在对应平台构建，或使用 CI 一键构建。')
            return None
        print(f'[警告] {msg}，总包将只包含已存在的平台。')

    if not zips:
        print('[跳过总包] 未找到任何平台 zip。')
        return None

    bundle_path = os.path.join(dist_dir, f'{APP_NAME}-all-{date}.zip')
    with zipfile.ZipFile(bundle_path, 'w', zipfile.ZIP_DEFLATED) as archive:
        for platform, path in zips.items():
            archive.write(path, os.path.basename(path))
    print(f'[总包] {bundle_path}（包含：{", ".join(zips)}）')
    return bundle_path


def main():
    parser = argparse.ArgumentParser(description=f'组装{APP_NAME}发布包')
    parser.add_argument('--platform', choices=['windows', 'linux', 'macos', 'all'],
                        help='要组装的平台；all 表示全部')
    parser.add_argument('--bundle', action='store_true',
                        help='在各平台 zip 之上再生成一个三平台总包')
    parser.add_argument('--bundle-only', action='store_true',
                        help='仅汇总已有平台 zip 生成总包（供 CI 汇总阶段使用）')
    parser.add_argument('--collect', metavar='DIR',
                        help='从目录递归收集平台 zip 到 dist/（用于汇总 CI 下载的 artifact）')
    parser.add_argument('--allow-partial', action='store_true',
                        help='总包允许缺少部分平台（默认要求三平台齐全）')
    args = parser.parse_args()

    if not args.platform and not args.bundle and not args.bundle_only and not args.collect:
        parser.error('请指定 --platform、--bundle、--bundle-only 或 --collect')

    date = datetime.datetime.now().strftime('%Y%m%d')

    if args.collect:
        print(f'===== 收集 artifact：{args.collect} =====')
        try:
            collect_artifacts(args.collect)
        except FileNotFoundError as exc:
            parser.error(f'收集目录不存在：{exc}')

    if args.bundle_only:
        build_bundle(date, require_all=not args.allow_partial)
        return

    if args.platform:
        platforms = list(PLATFORM_ARTIFACTS) if args.platform == 'all' else [args.platform]
        for platform in platforms:
            print(f'\n===== {platform} =====')
            try:
                build_release(platform, date)
            except FileNotFoundError as exc:
                print(f'跳过 {platform}：未找到构建产物 {exc}')

    if args.bundle:
        print('\n===== 汇总总包 =====')
        build_bundle(date, require_all=not args.allow_partial)


if __name__ == '__main__':
    main()
