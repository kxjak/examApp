# -*- coding: utf-8 -*-
"""题库处理工具（优化版 09）

本版在 gui08 基础上调整：案例题子题的 certificate_type_code 设为 NULL
（输出标记为 (NULL)，生成的 SQL 中为数据库 NULL）；案例题主题与非案例题
仍按适用证书清洗结果写入 A/B/C JSON 数组。

gui08 原有能力：
1. 「适用证书」取值清洗：只保留 A/a、B/b、C/c 与半角/全角逗号，其余字符（中文、
   数字、顿号、其他字母等）一律剔除，再按逗号拆分并统一为大写 A/B/C。
2. 「处理题目记录」：把成功解析的题目（案例题含主题与成功子题）的题干、题型、
   题号、来源文件、所在行号写入 log/处理题目记录-<日期>.xlsx 与题库处理日志。

gui07 原有能力：题型目录名兼容——“数字.题型”（如 1.判断题）与纯题型名（如 判断题）
都能解析；gui06 的选项数/子题数校验异常记录、同题去重、加密 zip 等规则保持不变。

校验规则：
- 非案例题：单选题 4 个选项、多选题 5 个选项、判断题 2 个选项；
- 案例题：应有 4 个子题，子题型为判断题/单选题，单选题 4 个选项、判断题 2 个选项。

解析规则：
1. 非案例题：题目之间以空白行分隔；题干以“数字.”开头，题干内容为数字点之后到第一个
   “适用证书”行之前；适用证书取最后一个“适用证书”行冒号后到“试题难度”行前的内容；
   选项为最后一个“试题难度”行后到第一个“正确答案”行前的内容；试题难度取最后一个
   “试题难度”行冒号后的内容；正确答案取第一个“正确答案”行冒号后的内容。
2. 案例题：主题目之间以空白行分隔；主题干为数字点之后到第一个“适用证书”行之前；
   “适用证书”“试题难度”位于主题干之后、子题干之前；子题从“试题难度”行后开始，
   以“正确答案”行结束，子题干行之后到“正确答案”行之前为选项。
3. 选项每行一条，格式为“大写字母.选项描述”，字母为选项标签，与正确答案对应。
4. 目录：二级目录为所属领域，三级目录为“数字.题型”或纯“题型”（如 1.判断题 /
   判断题），题库文件为 txt，文件名按 dict_exam_type 的值匹配（符号转全角后比对）。
5. 日志：按所属领域、题型统计成功/失败/总题目数；失败记录题号、题干、开始行。
   案例题的子题目单独容错：某个子题失败不影响同案例其他子题输出，失败子题单独记录
   题号、所在行、题干及原因（与主题失败区分统计）。
6. 同题记录（基于题库文件，在解析阶段判定；不改变原有解析规则）：
   - 非案例题与案例题主题：同所属领域、同题型、题干完全相同视为同题；
   - 案例题子题：题型取子题推断出的题型（判断题/单选题/多选题），
     且只在同一个案例题内部（同一来源文件 + 主题号 + 主题目所在行号）比对，
     同题型、子题题干完全相同才视为同题；不同案例题之间的子题不互判；
   - 同题判定在解析题库 txt 时就完成：重复题不进入去重数据，原始文件仍保留全部题目；
   - 同题明细写入 log/同题记录明细-<日期>.xlsx，列头见 DuplicateTracker.HEADERS；
     同题详情（保留/剔除、题库文件来源与行号）同步写入日志。
7. 输出目录（原有生成规则不变）：
   存放目录下的 log/（日志与同题明细）、csv/、xlsx/、genSql/（分片 SQL）、
   sql/（合并 SQL）。原始文件与去重文件均在解析时直接从题库内容生成，去重文件
   文件名在原名后加 -dedup（去重的英文简写），存入对应目录；不再按生成数据行 id
   过滤生成去重文件。合并 SQL 分原始与去重两份存入 sql/。
8. 加密压缩包（本版新增）：原始合并 SQL、去重合并 SQL 各自压缩为一个带密码的
   zip，均存入 sql/ 目录；压缩包文件名与合并 SQL 同名（扩展名改为 .zip）。
   采用 AES-256 加密；未设置密码时不生成压缩包，仅在日志中给出提示。
9. 选项数校验异常记录（本版新增，只记录异常题）：非案例题按题型校验选项数，
   案例题校验子题数是否为 4、子题型是否为判断题/单选题及其选项数；
   明细写入 log/选项数校验异常-<日期>.xlsx（两个 sheet），
   同时在题库处理日志中逐条输出，失败只告警不中断处理。
10. 适用证书清洗（本版新增）：逐个提取 A/a/B/b/C/c，其余字符（含中文、数字、
    顿号、全角/半角逗号等）一律剔除；不区分大小写，统一为大写数组。
11. 处理题目记录（本版新增）：逐条记录成功解析题目的题干、题型、题号、来源文件、
    所在行号，写入 log/处理题目记录-<日期>.xlsx 与题库处理日志。
12. 执行前清空存放目录：每次处理开始前清空 log/csv/xlsx/genSql/sql 五个输出子目录
    中的旧文件，避免历史结果重复混入；仅清空输出子目录，不触碰题库源文件。
13. 案例题子题的 certificate_type_code 设为 NULL（输出标记 (NULL)，SQL 中为 NULL）；
    案例题主题与非案例题仍按适用证书清洗结果写入 JSON 数组。
"""

import os
import sys
import shutil
import json
import datetime
import csv
import io
import time
import contextlib
import glob
import queue
import re
import subprocess
import threading
import traceback
from typing import List, Optional, TextIO, Union

import pandas as pd

# 加密 zip 需要 pyzipper（AES-256）；缺失时仅跳过压缩，不影响题库处理主流程
try:
    import pyzipper
except ImportError:
    pyzipper = None

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, scrolledtext
except ImportError:  # 无图形界面的环境（如部分 Linux 服务器）走命令行回退
    tk = None

dict_exam_type = {'C': '综合篇', 'F': '法规', 'G': '管理', 'J': '技术',
                  'J01': '技术（交安机电）', 'J02': '技术（普通）'}
dict_exam_type1 = {'C': 'synthesis', 'F': 'law', 'G': 'manage',
                   'J': 'technic', 'J01': 'technic01', 'J02': 'technic02'}

# ---------------------------------------------------------------------------
# 常量与正则
# ---------------------------------------------------------------------------
FIELD_CERT = '适用证书'
FIELD_DIFF = '试题难度'
FIELD_ANSWER = '正确答案'

QUESTION_TYPES = ('判断题', '单选题', '多选题', '案例题')
QUESTION_TYPE_CODE = {'判断题': 'J', '单选题': 'S', '多选题': 'M', '案例题': 'C'}
TYPE_NAME_BY_CODE = {code: name for name, code in QUESTION_TYPE_CODE.items()}
TYPE_FILE_PART = {'判断题': 'judge', '单选题': 'radio',
                  '多选题': 'multiple', '案例题': 'case'}

# 输出子目录与去重文件后缀
DIR_LOG = 'log'
DIR_CSV = 'csv'
DIR_XLSX = 'xlsx'
DIR_GEN_SQL = 'genSql'
DIR_SQL = 'sql'
OUTPUT_DIRS = (DIR_LOG, DIR_CSV, DIR_XLSX, DIR_GEN_SQL, DIR_SQL)
DEDUP_SUFFIX = '-dedup'  # 去重（deduplicate）的英文简写


def ensure_output_dirs(save_dir):
    """在存放目录下建立所需的五个子目录（已存在则跳过）。"""
    for name in OUTPUT_DIRS:
        os.makedirs(os.path.join(save_dir, name), exist_ok=True)


def clear_output_dirs(save_dir):
    """处理前清空存放目录下的五个输出子目录，避免历史文件重复混入。

    仅删除 log/csv/xlsx/genSql/sql 内的旧文件与子目录并重建空目录，
    不触碰存放目录根下的其他文件，也不影响题库源文件。
    返回清理的文件/子目录数量。
    """
    removed = 0
    for name in OUTPUT_DIRS:
        target = os.path.join(save_dir, name)
        if os.path.isdir(target):
            for entry in os.listdir(target):
                path = os.path.join(target, entry)
                try:
                    if os.path.isdir(path) and not os.path.islink(path):
                        shutil.rmtree(path)
                    else:
                        os.remove(path)
                    removed += 1
                except OSError:
                    pass
        os.makedirs(target, exist_ok=True)
    return removed

# 题型目录名：允许“1.判断题”这类带数字序号的写法，也允许“判断题”这种纯题型名。
DIR_RE = re.compile(r'^\s*(?:\d+\s*[.．]\s*)?(判断题|单选题|多选题|案例题)\s*$')


def parse_type_dir_name(name):
    """从三级目录名解析题型；支持“数字.题型”和纯“题型”两种写法。"""
    match = DIR_RE.match(name)
    return match.group(1) if match else None
STEM_RE = re.compile(r'^\s*(\d+)\s*[.．]\s*(.*)$')
OPTION_RE = re.compile(r'^\s*([A-Za-z])\s*[.．]\s*(.*)$')

ROW_COLUMNS = [
    'id', 'domain_code', 'question_number', 'certificate_type_code',
    'question_type_code', 'test_site_code', 'difficulty_level',
    'parent_node_id', 'topic', 'topic_img', 'options', 'answer',
    'create_user_id', 'create_user_name', 'create_time',
    'update_user_id', 'update_user_name', 'update_time', 'is_del',
]


# ---------------------------------------------------------------------------
# 通用小工具
# ---------------------------------------------------------------------------
def to_full_width_symbols(text: str) -> str:
    """把半角符号转为全角后再比对（字母、数字保持不变）。"""
    out = []
    for ch in text:
        code = ord(ch)
        if 0x21 <= code <= 0x7E and not ch.isalnum():
            out.append(chr(code + 0xFEE0))
        else:
            out.append(ch)
    return ''.join(out)


def normalize_exam_type_name(file_name: str) -> str:
    """题库文件名（不含扩展名）转全角符号，用于与 dict_exam_type 的值匹配。"""
    return to_full_width_symbols(file_name)


def split_blocks(lines: List[str]):
    """按空白行切分题目块。

    返回 [(开始行号(1 基), 去空白后的行列表, 各行对应的原始行号列表), ...]。
    原始行号与块内行列表一一对应，用于定位某个子题在文件中的实际行号。
    """
    blocks = []
    current = []
    current_line_nos = []
    start_line = 1
    for line_no, raw in enumerate(lines, start=1):
        if raw.strip() == '':
            if current:
                blocks.append((start_line, current, current_line_nos))
                current = []
                current_line_nos = []
        else:
            if not current:
                start_line = line_no
            # 兼容文件内或拼接产生的 UTF-8 BOM，避免行首 \ufeff 破坏题干/选项/字段匹配
            current.append(raw.strip().lstrip('\ufeff').strip())
            current_line_nos.append(line_no)
    if current:
        blocks.append((start_line, current, current_line_nos))
    return blocks


def find_field(block: List[str], prefix: str, last: bool = False):
    """查找以指定字段开头的行下标；last=True 取最后一个，否则取第一个。"""
    found = [i for i, line in enumerate(block) if line.startswith(prefix)]
    if not found:
        return None
    return found[-1] if last else found[0]


def field_value(line: str) -> str:
    """取字段行冒号后面的内容，兼容半角/全角冒号。"""
    parts = re.split(r'[:：]', line, maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else line.strip()


def parse_stem(stem_lines: List[str]):
    """解析题干：返回 (题号, 题干内容)。题号取题干开头的数字部分。"""
    if not stem_lines:
        return None, ''
    match = STEM_RE.match(stem_lines[0])
    if not match:
        return None, ''
    number = int(match.group(1))
    # 数字点之后的内容 + 后续题干行（中文题干按原顺序拼接）
    content = ''.join([match.group(2)] + list(stem_lines[1:])).strip()
    return number, content


def parse_certificate(cert_lines: List[str]) -> str:
    """适用证书内容：逐个提取 A/a/B/b/C/c，其余字符一律剔除。

    大小写不敏感，最终统一为大写；半角/全角逗号、顿号、中文、数字等
    只作为分隔符被忽略，结果写为 JSON 数组。
    """
    if not cert_lines:
        return '[]'
    values = [field_value(cert_lines[0])]
    values.extend(x.strip() for x in cert_lines[1:])
    raw = ''.join(values)
    # A/B/C 是单字母取值：逐个提取 A/a/B/b/C/c，其余字符（含中文、数字、
    # 顿号、全角/半角逗号等）只作为分隔符被忽略；大小写不敏感，统一大写。
    codes = [ch.upper() for ch in raw if ch.upper() in ('A', 'B', 'C')]
    return json.dumps(codes, ensure_ascii=False)


def parse_options(option_lines: List[str]):
    """解析选项，每行为“大写字母.选项描述”；返回 (选项 JSON, 标签列表, 答案字母数)。"""
    options = []
    labels = []
    for raw in option_lines:
        line = raw.strip()
        if not line:
            continue
        match = OPTION_RE.match(line)
        if not match:
            raise ValueError(f'选项格式不符合“大写字母.选项描述”：{line}')
        labels.append(match.group(1).upper())
        options.append({'label': match.group(1).upper(),
                        'value': match.group(2).strip()})
    if not options:
        raise ValueError('未解析到任何选项')
    return json.dumps(options, ensure_ascii=False), labels


def parse_answer(line: str) -> str:
    """取“正确答案”行中的大写字母，多选时去重拼接（如 A，B -> AB）。"""
    text = field_value(line).replace(' ', '').replace('，', ',').replace('、', ',')
    letters = re.findall(r'[A-Za-z]', text)
    # 保持出现顺序并去重
    seen = set()
    result = []
    for ch in letters:
        upper = ch.upper()
        if upper not in seen:
            seen.add(upper)
            result.append(upper)
    return ''.join(result)


def difficulty_code(line: str) -> int:
    """试题难度：含“难”记 2，否则记 1。"""
    return 2 if '难' in field_value(line) else 1


def build_row(seq_id, domain_code, question_number, certificate_type_code,
              question_type_code, test_site_code, difficulty, parent_node_id,
              topic, options, answer, create_time):
    """组装与原有输出完全一致的数据行。"""
    return {
        'id': seq_id,
        'domain_code': domain_code,
        'question_number': question_number,
        'certificate_type_code': certificate_type_code,
        'question_type_code': question_type_code,
        'test_site_code': test_site_code,
        'difficulty_level': difficulty,
        'parent_node_id': parent_node_id,
        'topic': topic,
        'topic_img': '(NULL)',
        'options': options,
        'answer': answer,
        'create_user_id': 0,
        'create_user_name': '系统维护人员',
        'create_time': create_time,
        'update_user_id': '(NULL)',
        'update_user_name': '',
        'update_time': '(NULL)',
        'is_del': 0,
    }


# ---------------------------------------------------------------------------
# 题目解析：非案例题 / 案例题
# ---------------------------------------------------------------------------
def parse_normal_question(block: List[str], question_type: str, domain_code: str,
                          exam_type_code: str, seq_id: int, create_time: str):
    """解析一道非案例题（判断/单选/多选）。"""
    cert_first = find_field(block, FIELD_CERT)
    cert_last = find_field(block, FIELD_CERT, last=True)
    diff_last = find_field(block, FIELD_DIFF, last=True)
    answer_first = find_field(block, FIELD_ANSWER)

    if cert_first is None or cert_last is None:
        raise ValueError(f'缺少“{FIELD_CERT}”行')
    if diff_last is None:
        raise ValueError(f'缺少“{FIELD_DIFF}”行')
    if answer_first is None:
        raise ValueError(f'缺少“{FIELD_ANSWER}”行')
    if not (cert_last < diff_last < answer_first):
        raise ValueError(f'字段顺序异常：适用证书({cert_last})/试题难度({diff_last})/正确答案({answer_first})')

    question_number, topic = parse_stem(block[:cert_first])
    if question_number is None or not topic:
        raise ValueError('题干未以“数字.”开头或题干为空')

    certificate = parse_certificate(block[cert_last:diff_last])
    level = difficulty_code(block[diff_last])
    options_json, _labels = parse_options(block[diff_last + 1:answer_first])
    answer = parse_answer(block[answer_first])
    if not answer:
        raise ValueError('“正确答案”行未解析到字母')

    row = build_row(
        seq_id=seq_id, domain_code=domain_code, question_number=question_number,
        certificate_type_code=certificate,
        question_type_code=QUESTION_TYPE_CODE[question_type],
        test_site_code=exam_type_code, difficulty=level,
        parent_node_id='(NULL)', topic=topic, options=options_json,
        answer=answer, create_time=create_time,
    )
    return [row], question_number, seq_id + 1


def parse_case_question(block: List[str], line_numbers: List[int], domain_code: str,
                        exam_type_code: str, seq_id: int, create_time: str):
    """解析一道案例题（主题目 + 若干子题目）。

    主题目按原规则解析，主题失败时仍整体抛出异常；子题目逐个独立解析，
    单个子题失败不中断整道案例题，而是收集其题号、所在行、题干和失败原因，
    随结果一并返回，由调用方写入日志。

    返回 (数据行, 主题号, 下一编号, 子题失败列表, 同题记录元信息列表)。
    元信息中每项含 kind / number / topic / line / question_type，供同题记录使用。
    """
    cert_first = find_field(block, FIELD_CERT)
    cert_last = find_field(block, FIELD_CERT, last=True)
    diff_last = find_field(block, FIELD_DIFF, last=True)

    if cert_first is None or cert_last is None:
        raise ValueError(f'缺少“{FIELD_CERT}”行')
    if diff_last is None:
        raise ValueError(f'缺少“{FIELD_DIFF}”行')
    if cert_last > diff_last:
        raise ValueError('字段顺序异常：适用证书位于试题难度之后')

    parent_number, parent_topic = parse_stem(block[:cert_first])
    if parent_number is None or not parent_topic:
        raise ValueError('主题干未以“数字.”开头或主题干为空')

    parent_id = seq_id
    parent_row = build_row(
        seq_id=parent_id, domain_code=domain_code, question_number=parent_number,
        certificate_type_code=parse_certificate(block[cert_last:diff_last]),
        question_type_code=QUESTION_TYPE_CODE['案例题'],
        test_site_code=exam_type_code, difficulty=difficulty_code(block[diff_last]),
        parent_node_id='(NULL)', topic=parent_topic,
        options='(NULL)', answer='(NULL)', create_time=create_time,
    )
    rows = [parent_row]
    sub_failures = []
    item_meta = [{
        'kind': 'parent',
        'number': parent_number,
        'topic': parent_topic,
        'line': line_numbers[0] if line_numbers else None,
        'question_type': '案例题',
    }]

    # 子题：从“试题难度”行之后开始，每个“正确答案”行结束一道子题
    sub_lines = block[diff_last + 1:]
    sub_line_numbers = line_numbers[diff_last + 1:]
    if not sub_lines:
        raise ValueError('“试题难度”行之后没有子题目')

    sub_blocks = []  # (子题行列表, 对应原始行号列表)
    current, current_line_nos = [], []
    for line, line_no in zip(sub_lines, sub_line_numbers):
        current.append(line)
        current_line_nos.append(line_no)
        if line.startswith(FIELD_ANSWER):
            sub_blocks.append((current, current_line_nos))
            current, current_line_nos = [], []
    if current:
        # 末尾子题没有“正确答案”行，单独记为失败子题而非丢弃整道案例
        number, topic = parse_stem(current[:1])
        sub_failures.append({
            'question_number': number,
            'topic': topic or (current[0] if current else ''),
            'line': current_line_nos[0] if current_line_nos else None,
            'reason': '子题缺少“正确答案”行',
            'parent_number': parent_number,
        })

    for index, (sub_block, sub_nums) in enumerate(sub_blocks, start=1):
        sub_number, sub_topic = None, ''
        try:
            sub_number, sub_topic = parse_stem(sub_block[:1])
            if sub_number is None or not sub_topic:
                raise ValueError('子题干未以“数字.”开头或子题干为空')
            options_json, labels = parse_options(sub_block[1:-1])
            answer = parse_answer(sub_block[-1])
            if not answer:
                raise ValueError('子题“正确答案”行未解析到字母')

            # 子题题型：2 个选项且单答案 -> 判断题；多选项单答案 -> 单选题；其余 -> 多选题
            if len(labels) == 2 and len(answer) == 1:
                sub_type_code = QUESTION_TYPE_CODE['判断题']
            elif len(labels) > 2 and len(answer) == 1:
                sub_type_code = QUESTION_TYPE_CODE['单选题']
            else:
                sub_type_code = QUESTION_TYPE_CODE['多选题']

            seq_id += 1
            rows.append(build_row(
                seq_id=seq_id, domain_code=domain_code, question_number=sub_number,
                certificate_type_code='(NULL)',  # 案例题子题适用证书设为 NULL
                question_type_code=sub_type_code,
                test_site_code=exam_type_code,
                difficulty=parent_row['difficulty_level'],
                parent_node_id=parent_id, topic=sub_topic,
                options=options_json, answer=answer, create_time=create_time,
            ))
            item_meta.append({
                'kind': 'sub',
                'number': sub_number,
                'topic': sub_topic,
                'line': sub_nums[0] if sub_nums else None,
                'question_type': TYPE_NAME_BY_CODE[sub_type_code],
                'option_count': len(labels),  # 选项数校验用，不改变原有输出
            })
        except Exception as exc:
            # 题号取子题干数字部分；解析不出时以子题序号兜底
            sub_failures.append({
                'question_number': sub_number if sub_number is not None else index,
                'topic': sub_topic or (sub_block[0] if sub_block else ''),
                'line': sub_nums[0] if sub_nums else None,
                'reason': str(exc),
                'parent_number': parent_number,
            })

    # 子题数按题库中实际切分出的子题块计（含解析失败的子题），供选项数校验使用
    item_meta[0]['sub_count'] = len(sub_blocks) + len(sub_failures)
    return rows, parent_number, seq_id + 1, sub_failures, item_meta


# ---------------------------------------------------------------------------
# CSV / XLSX / SQL 输出（沿用原有格式）
# ---------------------------------------------------------------------------
def csv_to_sql_insert(csv_file, table_name, chunk_size):
    with open(csv_file, 'r', newline='', encoding='utf8', errors='ignore') as file:
        reader = csv.reader(file)
        headers = next(reader)
        columns = ', '.join(map(lambda x: f'`{x}`', headers))
        insert_template = f'INSERT INTO {table_name} ({columns}) VALUES\n'
        statements = []
        for row in reader:
            row_values = ', '.join('NULL' if value.strip().upper() in ('(NULL)', 'NULL')
                                   else f"'{value}'" for value in row)
            statements.append(f'({row_values}),\n')
        chunked = [statements[i:i + chunk_size]
                   for i in range(0, len(statements), chunk_size)]
        return [insert_template + ''.join(chunk)[:-2] + ';\n' for chunk in chunked]


def write_to_sql_files_utf8(sql_statements, base_path, file_name, table_name):
    for i, statement in enumerate(sql_statements, start=1):
        file_path = os.path.join(base_path, f'{file_name}-{table_name}-utf8-{i}.sql')
        with open(file_path, 'w', newline='', encoding='utf8') as f:
            f.write(statement)


def write_outputs(rows, domain_name, question_type, save_dir, table_name,
                  chunk_size, date_str, suffix=''):
    """将某一领域、题型的处理结果写出为 xlsx / csv / sql。

    xlsx 存入 xlsx/，csv 存入 csv/，分片 sql 存入 genSql/。
    suffix 用于去重文件（如 -dedup），加在文件名末尾、扩展名之前。
    """
    if not rows:
        print(f'  [提示] {domain_name}/{question_type}{suffix} 无数据，跳过输出。')
        return
    ensure_output_dirs(save_dir)
    df = pd.DataFrame(rows, columns=ROW_COLUMNS)
    domain_part = 'road' if domain_name == '公路' else 'water'
    filename = (f'exam_question_bank_{TYPE_FILE_PART[question_type]}_'
                f'{domain_part}-{date_str}{suffix}')
    xlsx_path = os.path.join(save_dir, DIR_XLSX, filename + '.xlsx')
    csv_path = os.path.join(save_dir, DIR_CSV, filename + '.csv')
    gen_sql_dir = os.path.join(save_dir, DIR_GEN_SQL)
    df.to_excel(xlsx_path, index=False)
    xlsx_to_csv(xlsx_path, csv_path)
    sql_statements = csv_to_sql_insert(csv_path, table_name, chunk_size)
    write_to_sql_files_utf8(sql_statements, gen_sql_dir, filename, table_name)
    print(f'  [输出] {filename}.xlsx / .csv / .sql（{len(rows)} 行）')


def xlsx_to_csv(file_path, csv_path=None):
    excel_data = pd.read_excel(file_path)
    if csv_path is None:
        base, _ext = os.path.splitext(file_path)
        csv_path = base + '.csv'
    excel_data.to_csv(csv_path, index=False, encoding='utf-8')


# ---------------------------------------------------------------------------
# 日志统计
# ---------------------------------------------------------------------------
class ProcessLogger:
    """同时向控制台（GUI 日志）与日志文件输出统计信息。"""

    def __init__(self, save_dir, date_str):
        self.lines = []
        log_dir = os.path.join(save_dir, DIR_LOG)
        os.makedirs(log_dir, exist_ok=True)
        self.log_path = os.path.join(log_dir, f'题库处理日志-{date_str}.txt')

    def log(self, text=''):
        print(text)
        self.lines.append(text)

    def flush(self):
        try:
            with open(self.log_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(self.lines) + '\n')
        except Exception as exc:
            print(f'[警告] 日志写入失败：{exc}')


class DuplicateTracker:
    """在解析题库文件时即时识别同题，记录信息全部来自题库文件。

    - 非案例题与案例题主题：按同领域、同题型、题干判断；
    - 案例题子题：题型取子题推断出的题型（判断题/单选题/多选题），
      且限定在同一个案例题内部（通过 scope 区分）比对，跨案例题不互判。

    add() 在登记时即返回当前题是否为重复题：组内首次出现为 False（保留），
    再次出现为 True（剔除）。去重数据由此标志决定，不再按生成数据行 id 过滤。
    """

    HEADERS = ['所属领域', '题型', '题目来源的文件', '主题号', '主题题干',
               '主题目所在行号', '子题号', '子题题干', '子题目所在行号']

    def __init__(self):
        self.records = []
        self._groups = {}

    def add(self, domain_name, question_type, source_file,
            parent_number, parent_topic, parent_line,
            sub_number='', sub_topic='', sub_line='', scope=None,
            row_ids=None, force_duplicate=False):
        """登记一道题库文件中的题目，返回是否为重复题。

        scope 为额外比对范围键：案例题子题传所属案例题的唯一标识，
        使其只在同一个案例题内部判同题；主题目与非案例题不传。
        force_duplicate 用于案例主题重复时级联剔除其下属子题。
        row_ids 仅为兼容保留，不参与同题判定与去重数据生成。
        """
        match_topic = (sub_topic or parent_topic or '').strip()
        if not match_topic:
            return False
        key = (domain_name, question_type, match_topic, scope)
        is_duplicate = bool(force_duplicate) or (key in self._groups)
        rec = {
            '所属领域': domain_name,
            '题型': question_type,
            '题目来源的文件': source_file,
            '主题号': parent_number,
            '主题题干': parent_topic,
            '主题目所在行号': parent_line,
            '子题号': sub_number,
            '子题题干': sub_topic,
            '子题目所在行号': sub_line,
            '_match_topic': match_topic,  # 内部比对键，不写入 Excel
            '_scope': scope,              # 内部比对范围，不写入 Excel
            '_is_duplicate': is_duplicate,
            '_row_ids': list(row_ids or []),
        }
        self.records.append(rec)
        self._groups.setdefault(key, []).append(rec)
        return is_duplicate

    def duplicate_row_ids(self):
        """兼容旧接口：返回被判为重复的数据行 id（新流程不以此为去重依据）。"""
        return {rid for rec in self.records
                if rec['_is_duplicate'] for rid in rec['_row_ids']}

    def format_log_lines(self):
        """生成同题详情日志行，按组列出保留项与被剔除项（信息均来自题库文件）。"""
        lines = []
        for key, recs in self._groups.items():
            if len(recs) < 2:
                continue
            domain_name, question_type, match_topic, scope = key
            scope_text = f' 比对范围={scope[0]}#{scope[1]}@{scope[2]}行' if scope else ''
            lines.append(f'  [同题组] 领域={domain_name} 题型={question_type} '
                         f'比对题干={match_topic}{scope_text}')
            for rec in recs:
                mark = '剔除' if rec['_is_duplicate'] else '保留'
                if rec['子题号'] not in ('', None):
                    detail = (f'主题号={rec["主题号"]} 子题号={rec["子题号"]} '
                              f'子题题干={rec["子题题干"]} 子题行号={rec["子题目所在行号"]}')
                else:
                    detail = (f'题号={rec["主题号"]} 题干={rec["主题题干"]} '
                              f'行号={rec["主题目所在行号"]}')
                lines.append(f'    [{mark}] 来源文件={rec["题目来源的文件"]} {detail}')
        return lines

    def write_excel(self, save_dir, date_str):
        """把重复题目写入 Excel，返回 (文件路径, 重复组数, 明细行数)。"""
        detail = []
        duplicate_groups = 0
        for recs in self._groups.values():
            if len(recs) < 2:
                continue
            duplicate_groups += 1
            # 同一组内按首次出现顺序输出，便于对照来源文件与行号
            for rec in recs:
                detail.append({header: rec[header] for header in self.HEADERS})

        log_dir = os.path.join(save_dir, DIR_LOG)
        os.makedirs(log_dir, exist_ok=True)
        file_path = os.path.join(log_dir, f'同题记录明细-{date_str}.xlsx')
        pd.DataFrame(detail, columns=self.HEADERS).to_excel(file_path, index=False)
        return file_path, duplicate_groups, len(detail)


class OptionCountValidator:
    """校验选项数 / 案例题子题数，只记录不符合规则的题目。

    规则：
    - 非案例题：单选题 4、多选题 5、判断题 2 个选项；
    - 案例题：子题数应为 4，子题型仅判断题/单选题，判断题 2、单选题 4 个选项。

    明细写入 log/选项数校验异常-<日期>.xlsx（非案例题、案例题两个 sheet），
    同时可用 format_log_lines() 输出逐条日志。校验只记录，不改动解析与输出。
    """

    NORMAL_HEADERS = ['所属领域', '题型', '来源文件名', '题号', '所在行', '题干', '选项数']
    CASE_HEADERS = ['所属领域', '主题型', '来源文件名', '主题号', '主题所在行', '主题干',
                    '子题数', '子题号', '子题型', '子题所在行', '子题干', '子题选项数']

    EXPECTED_OPTIONS = {'判断题': 2, '单选题': 4, '多选题': 5}
    EXPECTED_CASE_SUB_COUNT = 4
    CASE_ALLOWED_TYPES = ('判断题', '单选题')

    def __init__(self):
        self.normal_records = []
        self.case_records = []

    def add_normal(self, domain_name, question_type, source_file,
                   number, line, topic, option_count):
        """登记一道非案例题；选项数不符规则时记录并返回 True。"""
        expected = self.EXPECTED_OPTIONS.get(question_type)
        if expected is None or option_count == expected:
            return False
        self.normal_records.append({
            '所属领域': domain_name, '题型': question_type, '来源文件名': source_file,
            '题号': number, '所在行': line, '题干': topic, '选项数': option_count,
            '_expected': expected,
        })
        return True

    def add_case(self, domain_name, source_file, parent, sub_items, sub_count):
        """登记一道案例题（含其成功解析的子题）。

        parent: {'number', 'topic', 'line'}；sub_items: [{'number', 'question_type',
        'line', 'topic', 'option_count'}, ...]；sub_count 为题库中实际子题数。
        子题数不为 4 时记录全部子题；否则只记录题型/选项数异常的子题。
        """
        count_bad = sub_count != self.EXPECTED_CASE_SUB_COUNT
        bad_subs = []
        for sub in sub_items:
            qtype = sub.get('question_type')
            expected = self.EXPECTED_OPTIONS.get(qtype)
            type_bad = qtype not in self.CASE_ALLOWED_TYPES
            option_bad = expected is not None and sub.get('option_count') != expected
            if type_bad or option_bad:
                bad_subs.append((sub, expected, type_bad))
        if not count_bad and not bad_subs:
            return 0

        targets = [(sub, self.EXPECTED_OPTIONS.get(sub.get('question_type')), False)
                   for sub in sub_items] if count_bad else bad_subs
        for sub, expected, type_bad in targets:
            self.case_records.append({
                '所属领域': domain_name, '主题型': '案例题', '来源文件名': source_file,
                '主题号': parent.get('number'), '主题所在行': parent.get('line'),
                '主题干': parent.get('topic'), '子题数': sub_count,
                '子题号': sub.get('number'), '子题型': sub.get('question_type'),
                '子题所在行': sub.get('line'), '子题干': sub.get('topic'),
                '子题选项数': sub.get('option_count'),
                '_expected': expected, '_type_bad': type_bad, '_count_bad': count_bad,
            })
        return len(targets)

    def write_excel(self, save_dir, date_str):
        """写入两个 sheet，返回 (文件路径, 非案例题异常数, 案例题异常行数)。"""
        log_dir = os.path.join(save_dir, DIR_LOG)
        os.makedirs(log_dir, exist_ok=True)
        file_path = os.path.join(log_dir, f'选项数校验异常-{date_str}.xlsx')
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            pd.DataFrame([{h: rec[h] for h in self.NORMAL_HEADERS}
                          for rec in self.normal_records], columns=self.NORMAL_HEADERS).to_excel(
                writer, sheet_name='非案例题', index=False)
            pd.DataFrame([{h: rec[h] for h in self.CASE_HEADERS}
                          for rec in self.case_records], columns=self.CASE_HEADERS).to_excel(
                writer, sheet_name='案例题', index=False)
        return file_path, len(self.normal_records), len(self.case_records)

    def format_log_lines(self):
        """生成逐条异常日志行（正常题目不输出）。"""
        lines = []
        for rec in self.normal_records:
            lines.append(
                f'  [非案例题异常] 领域={rec["所属领域"]} 题型={rec["题型"]} '
                f'文件={rec["来源文件名"]} 题号={rec["题号"]} 所在行={rec["所在行"]} '
                f'题干={rec["题干"]} 选项数={rec["选项数"]}（应为{rec["_expected"]}）')
        for rec in self.case_records:
            reasons = []
            if rec['_count_bad']:
                reasons.append(f'子题数应为{self.EXPECTED_CASE_SUB_COUNT}')
            if rec['_type_bad']:
                reasons.append('子题型仅允许判断题/单选题')
            elif rec['_expected'] is not None and rec['子题选项数'] != rec['_expected']:
                reasons.append(f'选项数应为{rec["_expected"]}')
            lines.append(
                f'  [案例题异常] 领域={rec["所属领域"]} 主题型=案例题 '
                f'文件={rec["来源文件名"]} 主题号={rec["主题号"]} 主题行={rec["主题所在行"]} '
                f'主题干={rec["主题干"]} 子题数={rec["子题数"]} '
                f'子题号={rec["子题号"]} 子题型={rec["子题型"]} 子题行={rec["子题所在行"]} '
                f'子题干={rec["子题干"]} 子题选项数={rec["子题选项数"]}'
                f'（{"；".join(reasons)}）')
        return lines


class ProcessedQuestionRecorder:
    """记录成功解析的题目明细（案例题含主题与成功子题）。

    字段：题干、题型、题号、来源文件、所在行号。
    明细写入 log/处理题目记录-<日期>.xlsx，同时可用 format_log_lines()
    输出逐条日志。只记录，不改动解析结果与输出流程。
    """

    HEADERS = ['题干', '题型', '题号', '来源文件', '所在行号']

    def __init__(self):
        self.records = []

    def add(self, topic, question_type, number, source_file, line):
        """登记一道成功解析的题目。"""
        self.records.append({
            '题干': topic,
            '题型': question_type,
            '题号': number,
            '来源文件': source_file,
            '所在行号': line,
        })

    def write_excel(self, save_dir, date_str):
        """写入处理题目记录 Excel，返回 (文件路径, 记录条数)。"""
        log_dir = os.path.join(save_dir, DIR_LOG)
        os.makedirs(log_dir, exist_ok=True)
        file_path = os.path.join(log_dir, f'处理题目记录-{date_str}.xlsx')
        pd.DataFrame([{h: rec[h] for h in self.HEADERS} for rec in self.records],
                     columns=self.HEADERS).to_excel(
            file_path, index=False, sheet_name='处理题目记录')
        return file_path, len(self.records)

    def format_log_lines(self):
        """生成逐条处理记录日志行。"""
        return [
            f'  [处理记录] 文件={rec["来源文件"]} 题号={rec["题号"]} '
            f'题型={rec["题型"]} 所在行={rec["所在行号"]} 题干={rec["题干"]}'
            for rec in self.records
        ]


def log_summary(logger, domain_name, question_type, total, success, failed, failures):
    """按要求输出：领域、题型、成功/失败/总数，以及失败明细。"""
    logger.log(f'===== 统计：{domain_name} / {question_type} =====')
    logger.log(f'总题目数：{total}，处理成功：{success}，处理失败：{failed}')
    for item in failures:
        if item.get('is_sub'):
            logger.log(
                f'  [子题失败] 文件={item["file"]} 主题号={item["parent_number"]} '
                f'子题号={item["question_number"]} 所在行={item["line"]} '
                f'题干={item["topic"]} 原因={item["reason"]}'
            )
        else:
            logger.log(
                f'  [处理失败] 文件={item["file"]} 题号={item["question_number"]} '
                f'开始行={item["line"]} 题干={item["topic"]} 原因={item["reason"]}'
            )


# ---------------------------------------------------------------------------
# 目录发现与调度
# ---------------------------------------------------------------------------
def resolve_exam_type_code(txt_filename):
    """文件名（去扩展名）符号转全角后与 dict_exam_type 的值比对。"""
    stem = os.path.splitext(txt_filename)[0]
    normalized = normalize_exam_type_name(stem)
    for code, value in dict_exam_type.items():
        if normalize_exam_type_name(value) == normalized:
            return code
    return None


def process_one_type(file_path_read, domain_name, question_type, seq_id,
                     save_dir, table_name, chunk_size, date_str, create_time, logger,
                     tracker=None, option_validator=None, processed_recorder=None):
    """处理某领域下的某一种题型，返回 (数据行, 去重数据行, 下一编号, 统计)。

    tracker 可选：在解析题库 txt 时即时判定同题，重复题不进入去重数据；
    原始数据 rows 仍保留全部题目。同题记录信息直接来自题库文件。
    option_validator 可选：解析时校验选项数/子题数，只登记异常题，不改变数据。
    processed_recorder 可选：登记成功解析题目的题干/题型/题号/来源文件/所在行号。
    """
    total = success = failed = 0
    failures = []
    rows = []
    dedup_rows = []

    domain_dir = os.path.join(file_path_read, domain_name)
    if not os.path.isdir(domain_dir):
        logger.log(f'[警告] 领域目录不存在：{domain_dir}')
        return rows, dedup_rows, seq_id, (total, success, failed, failures)

    type_dirs = []
    for name in sorted(os.listdir(domain_dir)):
        full = os.path.join(domain_dir, name)
        dir_question_type = parse_type_dir_name(name)
        if os.path.isdir(full) and dir_question_type == question_type:
            type_dirs.append((name, full))

    if not type_dirs:
        logger.log(f'[警告] 未找到题型目录：{domain_dir} / (数字.){question_type}')

    for dir_name, type_dir in type_dirs:
        for txt_name in sorted(os.listdir(type_dir)):
            txt_path = os.path.join(type_dir, txt_name)
            if not os.path.isfile(txt_path) or not txt_name.lower().endswith('.txt'):
                continue
            exam_type_code = resolve_exam_type_code(txt_name)
            if exam_type_code is None:
                logger.log(f'  [跳过文件] {dir_name}/{txt_name}：文件名未在 dict_exam_type 中匹配到')
                continue

            print(f'  文件名：{os.path.splitext(txt_name)[0]}（考点类型代码：{exam_type_code}）')
            # utf-8-sig 自动剥离文件开头的 UTF-8 BOM，否则首行行首会残留 \ufeff
            with open(txt_path, 'r', encoding='utf-8-sig', errors='ignore') as file:
                lines = file.readlines()

            fallback_number = 0
            for start_line, block, line_numbers in split_blocks(lines):
                total += 1
                fallback_number += 1
                domain_code = 'G' if domain_name == '公路' else 'S'
                try:
                    if question_type == '案例题':
                        parsed, _num, seq_id, sub_failures, item_meta = parse_case_question(
                            block, line_numbers, domain_code, exam_type_code, seq_id, create_time)
                        rows.extend(parsed)
                        success += 1
                        # 处理题目记录：案例题主题与成功子题逐条登记
                        if processed_recorder is not None:
                            for meta in item_meta:
                                processed_recorder.add(
                                    meta['topic'], meta['question_type'],
                                    meta['number'], txt_name, meta['line'])
                        # 选项数/子题数校验：只登记异常，不影响解析与去重
                        if option_validator is not None:
                            parent_meta = item_meta[0]
                            sub_items = [m for m in item_meta[1:]]
                            option_validator.add_case(
                                domain_name, txt_name, parent_meta, sub_items,
                                parent_meta.get('sub_count', len(sub_items)))
                        parent_is_duplicate = False
                        if tracker is not None:
                            parent_meta = item_meta[0]
                            # item_meta 与 parsed 顺序一致：主题 + 成功解析的子题
                            for meta, row in zip(item_meta, parsed):
                                row_ids = [row['id']]
                                if meta['kind'] == 'parent':
                                    parent_is_duplicate = tracker.add(
                                        domain_name, meta['question_type'], txt_name,
                                        meta['number'], meta['topic'], meta['line'],
                                        row_ids=row_ids)
                                    if not parent_is_duplicate:
                                        dedup_rows.append(row)
                                else:
                                    # 子题只在所属案例题内判同题：用来源文件+主题号+主题行号
                                    # 作为 scope，避免跨案例题的相同子题被误判为同题。
                                    # 主题被剔除时级联剔除其下属子题，避免孤儿子题行。
                                    scope = (txt_name, parent_meta['number'], parent_meta['line'])
                                    is_duplicate = tracker.add(
                                        domain_name, meta['question_type'], txt_name,
                                        parent_meta['number'], parent_meta['topic'],
                                        parent_meta['line'],
                                        meta['number'], meta['topic'], meta['line'],
                                        scope=scope, row_ids=row_ids,
                                        force_duplicate=parent_is_duplicate)
                                    if not is_duplicate:
                                        dedup_rows.append(row)
                        else:
                            dedup_rows.extend(parsed)
                        # 子题失败单独统计，题号/所在行/题干均取失败子题自身信息，
                        # 成功子题照常输出，不再因单个子题出错丢弃整道案例题。
                        for sub in sub_failures:
                            failures.append({
                                'file': txt_name,
                                'question_number': sub['question_number'],
                                'line': sub['line'],
                                'topic': sub['topic'],
                                'reason': sub['reason'],
                                'parent_number': sub['parent_number'],
                                'is_sub': True,
                            })
                            failed += 1
                            total += 1
                    else:
                        parsed, _num, seq_id = parse_normal_question(
                            block, question_type, domain_code,
                            exam_type_code, seq_id, create_time)
                        rows.extend(parsed)
                        success += 1
                        if processed_recorder is not None:
                            processed_recorder.add(
                                parsed[0]['topic'], question_type,
                                _num, txt_name, start_line)
                        if option_validator is not None:
                            option_count = len(json.loads(parsed[0]['options']))
                            option_validator.add_normal(
                                domain_name, question_type, txt_name,
                                _num, start_line, parsed[0]['topic'], option_count)
                        if tracker is not None:
                            is_duplicate = tracker.add(domain_name, question_type, txt_name,
                                                       _num, parsed[0]['topic'], start_line,
                                                       row_ids=[r['id'] for r in parsed])
                            if not is_duplicate:
                                dedup_rows.extend(parsed)
                        else:
                            dedup_rows.extend(parsed)
                except Exception as exc:
                    failed += 1
                    # 题号优先取题干数字部分，解析失败时用块内序号兜底
                    stem_end = (find_field(block, FIELD_CERT)
                                or find_field(block, FIELD_DIFF)
                                or find_field(block, FIELD_ANSWER) or 1)
                    number, topic = parse_stem(block[:stem_end])
                    failures.append({
                        'file': txt_name,
                        'question_number': number if number is not None else fallback_number,
                        'line': start_line,
                        'topic': topic or (block[0] if block else ''),
                        'reason': str(exc),
                    })

    return rows, dedup_rows, seq_id, (total, success, failed, failures)


def run_processing(params):
    """题库处理调度逻辑：GUI 与命令行回退共用同一份实现。"""
    file_path_read = os.path.normpath(params['file_path_read'])
    domain_names = [x for x in params['domain_names'].replace(' ', '').split(',') if x]
    question_types = [x for x in params['question_types'].replace(' ', '').split(',') if x]
    seq_id = int(params['seq_id'])
    question_number = int(params['question_number'])  # 仅作为兼容参数保留
    table_name = params['table_name']
    chunk_size = int(params['chunk_size'])
    zip_password = params.get('zip_password', '')
    file_path_save = os.path.normpath(params['file_path_save']) if params['file_path_save'] else file_path_read
    os.makedirs(file_path_save, exist_ok=True)
    cleared = clear_output_dirs(file_path_save)
    print(f'已清空存放目录旧输出：{file_path_save}（清理 {cleared} 项）')

    now = datetime.datetime.now()
    date_str = now.strftime('%Y-%m-%d')
    create_time = now.strftime('%Y-%m-%d %H:%M:%S')
    logger = ProcessLogger(file_path_save, date_str)
    tracker = DuplicateTracker()
    option_validator = OptionCountValidator()
    processed_recorder = ProcessedQuestionRecorder()

    print('题库处理。。。。。。')
    logger.log(f'题库根目录：{file_path_read}')
    logger.log(f'起始编号：{seq_id}，起始题号参数：{question_number}（实际题号取题干数字部分）')

    grand_total = grand_success = grand_failed = 0
    dedup_batches = []  # (领域, 题型, 去重数据行)，解析时已剔除重复题
    for domain_name in domain_names:
        logger.log(f'\n领域类型：{domain_name}')
        for question_type in question_types:
            logger.log(f'题库类型：{question_type}')
            rows, dedup_rows, seq_id, (total, success, failed, failures) = process_one_type(
                file_path_read, domain_name, question_type, seq_id,
                file_path_save, table_name, chunk_size, date_str, create_time, logger,
                tracker, option_validator=option_validator,
                processed_recorder=processed_recorder)
            # 原有生成规则不变
            write_outputs(rows, domain_name, question_type, file_path_save,
                          table_name, chunk_size, date_str)
            dedup_batches.append((domain_name, question_type, dedup_rows))
            log_summary(logger, domain_name, question_type, total, success, failed, failures)
            grand_total += total
            grand_success += success
            grand_failed += failed

    logger.log('\n===== 总统计 =====')
    logger.log(f'总题目数：{grand_total}，处理成功：{grand_success}，处理失败：{grand_failed}')

    # 同题记录：明细 Excel 与详情日志，信息均来自题库文件，失败只告警
    try:
        dup_path, dup_groups, dup_rows = tracker.write_excel(file_path_save, date_str)
        logger.log('\n===== 同题记录（基于题库文件，解析阶段判定）=====')
        logger.log(f'发现同题 {dup_groups} 组，记录明细 {dup_rows} 条')
        logger.log(f'明细文件：{dup_path}')
        for line in tracker.format_log_lines():
            logger.log(line)
    except Exception as exc:
        logger.log(f'[警告] 同题记录明细写入失败：{exc}')

    # 选项数校验异常记录：只登记不符规则的题目，明细 Excel + 日志文本
    try:
        check_path, normal_bad, case_bad = option_validator.write_excel(file_path_save, date_str)
        logger.log('\n===== 选项数校验异常（只记录异常题）=====')
        logger.log('规则：非案例题 单选4/多选5/判断2 个选项；'
                   '案例题 4 个子题，子题型仅判断/单选（判断2/单选4 个选项）')
        logger.log(f'非案例题异常 {normal_bad} 条，案例题异常子题 {case_bad} 条')
        logger.log(f'明细文件：{check_path}')
        for line in option_validator.format_log_lines():
            logger.log(line)
    except Exception as exc:
        logger.log(f'[警告] 选项数校验明细写入失败：{exc}')

    # 处理题目记录：成功解析题目的题干/题型/题号/来源文件/所在行号
    try:
        record_path, record_count = processed_recorder.write_excel(file_path_save, date_str)
        logger.log('\n===== 处理题目记录（成功解析题目）=====')
        logger.log(f'共记录 {record_count} 条')
        logger.log(f'明细文件：{record_path}')
        for line in processed_recorder.format_log_lines():
            logger.log(line)
    except Exception as exc:
        logger.log(f'[警告] 处理题目记录写入失败：{exc}')

    # 去重文件：直接使用解析阶段得到的去重数据，不再按生成数据行 id 过滤
    try:
        dedup_total = 0
        logger.log('\n===== 去重生成（解析时已剔除重复题目）=====')
        for domain_name, question_type, dedup_rows in dedup_batches:
            write_outputs(dedup_rows, domain_name, question_type, file_path_save,
                          table_name, chunk_size, date_str, suffix=DEDUP_SUFFIX)
            dedup_total += len(dedup_rows)
        logger.log(f'去重后共保留 {dedup_total} 行数据')
    except Exception as exc:
        logger.log(f'[警告] 去重文件生成失败：{exc}')

    # 合并 SQL：原始与去重各一个文件，存入 sql 目录；再分别压缩为带密码的 zip
    try:
        merged_normal, merged_dedup = merge_sql_files(file_path_save, date_str)
        logger.log('\n===== SQL 合并 =====')
        logger.log(f'原始合并文件：{merged_normal or "无"}')
        logger.log(f'去重合并文件：{merged_dedup or "无"}')
        logger.log('\n===== 加密压缩包（sql 目录）=====')
        results = zip_sql_files((merged_normal, merged_dedup), zip_password)
        for index, (sql_path, zip_path) in enumerate(results):
            label = '原始' if index == 0 else '去重'
            logger.log(f'{label}压缩包：{zip_path or "未生成"}')
    except Exception as exc:
        logger.log(f'[警告] SQL 合并/压缩失败：{exc}')

    logger.flush()
    print('题库处理完成。。。。。。')
    print('题库结束编号：', seq_id)
    return seq_id


# ==================== 参数录入界面（Windows / Linux 通用） ====================
APP_TITLE = '题库处理工具 01'
MERGED_SQL_PREFIX = 'question-bank-imp'


def _read_text_compat(path):
    """优先按 UTF-8 读取（兼容 BOM），兼容历史 GBK 编码的 SQL 文件。"""
    try:
        with open(path, 'r', encoding='utf-8-sig') as f:
            return f.read()
    except UnicodeDecodeError:
        with open(path, 'r', encoding='gbk') as f:
            return f.read().lstrip('\ufeff')


def merge_sql_group(sql_files, output_path):
    """把一组 utf8 sql 分片合并为一个文件，返回参与合并的文件数。"""
    with open(output_path, 'w', encoding='utf-8', newline='') as out:
        for path in sorted(sql_files):
            content = _read_text_compat(path).strip()
            content = content.replace('(NULL)', 'NULL')
            if not content:
                continue
            out.write(f'-- ===== {os.path.basename(path)} =====\n')
            out.write(content)
            if not content.endswith(';'):
                out.write(';')
            out.write('\n\n')
    return len(sql_files)


def merge_sql_files(save_dir, date_str=None):
    """合并 genSql/ 下的 utf8 sql：原始合并为一个，去重合并为一个，均存入 sql/。

    返回 (原始合并路径, 去重合并路径)，无对应文件时该项为 None。
    """
    if not save_dir or not os.path.isdir(save_dir):
        raise ValueError(f'保存目录不存在：{save_dir}')
    ensure_output_dirs(save_dir)
    date_str = date_str or datetime.datetime.now().strftime('%Y-%m-%d')
    sql_dir = os.path.join(save_dir, DIR_SQL)
    gen_sql_dir = os.path.join(save_dir, DIR_GEN_SQL)

    all_sql = [path for path in glob.glob(os.path.join(gen_sql_dir, '*.sql'))
               if not os.path.basename(path).startswith(MERGED_SQL_PREFIX)]
    normal_files = [p for p in all_sql if DEDUP_SUFFIX not in os.path.basename(p)]
    dedup_files = [p for p in all_sql if DEDUP_SUFFIX in os.path.basename(p)]

    normal_path = os.path.join(sql_dir, f'{MERGED_SQL_PREFIX}{date_str}.sql')
    dedup_path = os.path.join(sql_dir, f'{MERGED_SQL_PREFIX}{date_str}{DEDUP_SUFFIX}.sql')

    if not all_sql:
        print('未找到可合并的 SQL 文件，跳过合并。')
        return None, None

    merged_normal = merged_dedup = None
    if normal_files:
        count = merge_sql_group(normal_files, normal_path)
        print(f'已合并 {count} 个原始 SQL 文件：{normal_path}')
        merged_normal = normal_path
    if dedup_files:
        count = merge_sql_group(dedup_files, dedup_path)
        print(f'已合并 {count} 个去重 SQL 文件：{dedup_path}')
        merged_dedup = dedup_path
    return merged_normal, merged_dedup


def zip_sql_files(merged_paths, password):
    """把合并后的 SQL（原始/去重，可各为 None）分别压缩为带密码的 zip。

    - 压缩文件与源 SQL 同名同目录（sql/），仅扩展名改为 .zip；
    - 使用 AES-256 加密，解压必须输入密码；
    - 返回 [(源SQL路径或None, zip路径或None), ...]，顺序与入参一致；
    - 未安装 pyzipper / 未给密码 / 源文件缺失时跳过并打印提示，不抛异常。
    """
    results = []
    if not password:
        print('[提示] 未设置压缩包密码，跳过加密 zip 生成。')
        return [(p, None) for p in merged_paths]
    if pyzipper is None:
        print('[警告] 未安装 pyzipper，无法生成加密 zip；请执行：pip install pyzipper')
        return [(p, None) for p in merged_paths]

    for sql_path in merged_paths:
        if not sql_path or not os.path.isfile(sql_path):
            results.append((sql_path, None))
            continue
        zip_path = os.path.splitext(sql_path)[0] + '.zip'
        try:
            with pyzipper.AESZipFile(zip_path, 'w',
                                     compression=pyzipper.ZIP_DEFLATED,
                                     encryption=pyzipper.WZ_AES) as zf:
                zf.setpassword(str(password).encode('utf-8'))
                zf.write(sql_path, arcname=os.path.basename(sql_path))
            print(f'已生成加密压缩包：{zip_path}')
            results.append((sql_path, zip_path))
        except Exception as exc:
            print(f'[警告] 压缩失败：{sql_path} -> {zip_path}：{exc}')
            results.append((sql_path, None))
    return results


# ---- 默认参数（GUI 表单与命令行共用；修改这里即可两处同时生效）----
DEFAULT_READ_DIR = '/data/other/question_bank/txt'
DEFAULT_SAVE_DIR = '/data/other/question_bank/save'
DEFAULT_DOMAIN_NAMES = '公路,水运'
DEFAULT_QUESTION_TYPES = '判断题,单选题,多选题,案例题'
DEFAULT_SEQ_ID = 100001
DEFAULT_QUESTION_NUMBER = 1
DEFAULT_TABLE_NAME = 'exam_question_bank'
DEFAULT_CHUNK_SIZE = 100000
DEFAULT_ZIP_PASSWORD = ''


def default_paths():
    """默认目录按脚本/可执行文件所在位置推导，兼容源码与 PyInstaller 打包运行。"""
    if getattr(sys, 'frozen', False):
        script_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(os.path.dirname(script_dir))
    read_dir = os.path.join(project_dir, 'files', '题库')
    save_dir = os.path.join(project_dir, 'files', '处理')
    if not os.path.isdir(read_dir):
        read_dir = script_dir
    if not os.path.isdir(save_dir):
        save_dir = read_dir
    return read_dir, save_dir


def build_params(file_path_read, domain_names, question_types, seq_id,
                 question_number, file_path_save, table_name, chunk_size,
                 zip_password=''):
    return {
        'file_path_read': file_path_read,
        'domain_names': domain_names,
        'question_types': question_types,
        'seq_id': seq_id,
        'question_number': question_number,
        'file_path_save': file_path_save,
        'table_name': table_name,
        'chunk_size': chunk_size,
        'zip_password': zip_password,
    }


class _QueueWriter:
    """把处理过程中的 print 输出同时送到界面日志和原控制台。"""

    def __init__(self, log_queue, stream=None):
        self.log_queue = log_queue
        self.stream = stream

    def write(self, text):
        if not text:
            return
        self.log_queue.put(text)
        if self.stream is not None:
            try:
                self.stream.write(text)
            except Exception:
                pass

    def flush(self):
        if self.stream is not None:
            try:
                self.stream.flush()
            except Exception:
                pass

    def isatty(self):
        return False


class QuestionBankApp:
    def __init__(self, root):
        self.root = root
        self.running = False
        self.log_queue = queue.Queue()
        root.title(APP_TITLE)
        root.geometry('820x760')
        root.minsize(720, 640)

        self.vars = {
            'file_path_read': tk.StringVar(value=DEFAULT_READ_DIR),
            'domain_names': tk.StringVar(value=DEFAULT_DOMAIN_NAMES),
            'question_types': tk.StringVar(value=DEFAULT_QUESTION_TYPES),
            'seq_id': tk.StringVar(value=str(DEFAULT_SEQ_ID)),
            'question_number': tk.StringVar(value=str(DEFAULT_QUESTION_NUMBER)),
            'file_path_save': tk.StringVar(value=DEFAULT_SAVE_DIR),
            'table_name': tk.StringVar(value=DEFAULT_TABLE_NAME),
            'chunk_size': tk.StringVar(value=str(DEFAULT_CHUNK_SIZE)),
            'zip_password': tk.StringVar(value=DEFAULT_ZIP_PASSWORD),
        }
        self.labels = {
            'file_path_read': '题库文件路径', 'domain_names': '领域类型',
            'question_types': '题库类型', 'seq_id': '起始编号',
            'question_number': '起始题号', 'file_path_save': '保存路径',
            'table_name': '题库表名', 'chunk_size': '分块大小',
            'zip_password': '压缩包密码',
        }

        form = ttk.LabelFrame(root, text='处理参数', padding=10)
        form.pack(fill='x', padx=12, pady=(12, 6))
        rows = [
            ('file_path_read', True), ('domain_names', False),
            ('question_types', False), ('seq_id', False),
            ('question_number', False), ('file_path_save', True),
            ('table_name', False), ('chunk_size', False),
            ('zip_password', False),
        ]
        for i, (key, browse) in enumerate(rows):
            ttk.Label(form, text=self.labels[key]).grid(row=i, column=0, sticky='w', padx=(0, 8), pady=4)
            show = '*' if key == 'zip_password' else None
            ttk.Entry(form, textvariable=self.vars[key], width=64,
                      show=show).grid(row=i, column=1, sticky='ew', pady=4)
            if browse:
                ttk.Button(form, text='浏览...', width=8,
                           command=lambda k=key: self._browse(k)).grid(row=i, column=2, padx=(8, 0), pady=4)
        form.columnconfigure(1, weight=1)

        hints = ttk.Label(root, text='提示：多个领域/题型用英文逗号分隔；题号取题干数字部分；保存路径留空则与题库文件路径相同；压缩包密码留空则不生成加密 zip。',
                          foreground='#555555')
        hints.pack(anchor='w', padx=14)

        # 底部按钮栏先 pack 到窗口底部，确保永远可见、不被日志区挤出窗口
        bottom = ttk.Frame(root, padding=(12, 0, 12, 12))
        bottom.pack(side='bottom', fill='x')
        self.status_var = tk.StringVar(value='就绪')
        ttk.Label(bottom, textvariable=self.status_var).pack(side='left')
        ttk.Button(bottom, text='退出', command=root.destroy).pack(side='right')
        ttk.Button(bottom, text='清空日志', command=self._clear_log).pack(side='right', padx=6)
        ttk.Button(bottom, text='合并SQL文件', command=self._merge_only).pack(side='right', padx=6)
        self.start_btn = ttk.Button(bottom, text='开始处理', command=self._start)
        self.start_btn.pack(side='right', padx=6)

        log_frame = ttk.LabelFrame(root, text='处理日志', padding=6)
        log_frame.pack(fill='both', expand=True, padx=12, pady=6)
        self.text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=14)
        self.text.pack(fill='both', expand=True)
        self.text.config(state=tk.DISABLED)

    def _browse(self, key):
        initial = self.vars[key].get() or os.path.expanduser('~')
        path = filedialog.askdirectory(title='选择目录', initialdir=initial)
        if path:
            self.vars[key].set(os.path.normpath(path))

    def _clear_log(self):
        self.text.config(state=tk.NORMAL)
        self.text.delete('1.0', tk.END)
        self.text.config(state=tk.DISABLED)

    def _log(self, text):
        self.text.config(state=tk.NORMAL)
        self.text.insert(tk.END, text)
        self.text.see(tk.END)
        self.text.config(state=tk.DISABLED)

    def _merge_only(self):
        save_dir = self.vars['file_path_save'].get().strip() or self.vars['file_path_read'].get().strip()
        if not save_dir or not os.path.isdir(save_dir):
            self.root.lift()
            messagebox.showerror(APP_TITLE, '保存路径不存在，请重新选择', parent=self.root)
            return
        try:
            with contextlib.redirect_stdout(_QueueWriter(self.log_queue)):
                merged_normal, merged_dedup = merge_sql_files(save_dir)
                zip_sql_files((merged_normal, merged_dedup),
                              self.vars['zip_password'].get().strip())
            if merged_normal or merged_dedup:
                self.status_var.set('SQL 合并完成（原始 + 去重）')
            self.root.after(100, self._poll)
        except Exception as exc:
            self.root.lift()
            messagebox.showerror(APP_TITLE, f'合并失败：{exc}', parent=self.root)

    def _collect(self):
        params = {key: var.get().strip() for key, var in self.vars.items()}
        if not params['file_path_read'] or not os.path.isdir(params['file_path_read']):
            raise ValueError('题库文件路径不存在，请重新选择')
        if not params['domain_names'] or not params['question_types']:
            raise ValueError('领域类型和题库类型不能为空')
        if not params['table_name']:
            raise ValueError('题库表名不能为空')
        for key in ('seq_id', 'question_number', 'chunk_size'):
            try:
                value = int(params[key])
            except ValueError:
                raise ValueError(f'{self.labels[key]}必须是整数')
            if value <= 0:
                raise ValueError(f'{self.labels[key]}必须大于 0')
            params[key] = value
        return params

    def _start(self):
        if self.running:
            return
        try:
            params = self._collect()
        except ValueError as exc:
            self.root.lift()
            messagebox.showerror(APP_TITLE, str(exc), parent=self.root)
            return
        self.running = True
        self.start_time = time.time()
        self.start_btn.config(state=tk.DISABLED)
        self.status_var.set('正在处理... 0 秒')
        self._log('\n===== 开始处理 =====\n')
        self._log(f'开始时间：{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        threading.Thread(target=self._worker, args=(params,), daemon=True).start()
        self.root.after(100, self._poll)

    def _worker(self, params):
        """在独立进程中执行处理，GUI 线程只负责刷新界面，避免“未响应”。"""
        ok, message = True, ''
        try:
            if getattr(sys, 'frozen', False):
                cmd = [sys.executable]
            else:
                cmd = [sys.executable, os.path.abspath(__file__)]
            cmd += [
                '--no-gui',
                '--file_path_read', params['file_path_read'],
                '--domain_names', params['domain_names'],
                '--question_types', params['question_types'],
                '--seq_id', str(params['seq_id']),
                '--question_number', str(params['question_number']),
                '--file_path_save', params['file_path_save'],
                '--table_name', params['table_name'],
                '--chunk_size', str(params['chunk_size']),
                '--zip_password', params['zip_password'],
            ]
            env = os.environ.copy()
            env['PYTHONUNBUFFERED'] = '1'
            kwargs = dict(stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, encoding='utf-8', errors='replace', bufsize=1, env=env)
            if sys.platform == 'win32':
                kwargs['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
            proc = subprocess.Popen(cmd, **kwargs)
            for line in proc.stdout:
                self.log_queue.put(line)
            proc.stdout.close()
            code = proc.wait()
            ok = code == 0
            message = '' if ok else f'处理进程退出码：{code}，请查看日志中的错误详情。'
        except Exception as exc:
            ok = False
            message = f'{exc}\n{traceback.format_exc()}'
        finally:
            self.log_queue.put(('__DONE__', (ok, message)))

    def _poll(self):
        try:
            while True:
                item = self.log_queue.get_nowait()
                if isinstance(item, tuple) and item and item[0] == '__DONE__':
                    ok, message = item[1]
                    self.running = False
                    self.start_btn.config(state=tk.NORMAL)
                    elapsed = time.time() - getattr(self, 'start_time', time.time())
                    self._log(f'用时：{elapsed:.1f} 秒\n')
                    if ok:
                        self.status_var.set(f'处理完成（{elapsed:.0f} 秒）')
                        self._log('===== 处理完成 =====\n')
                    else:
                        self.status_var.set('处理失败')
                        self._log('错误：' + message + '\n')
                        self.root.lift()
                        messagebox.showerror(APP_TITLE, message, parent=self.root)
                    return
                self._log(str(item))
        except queue.Empty:
            pass
        if self.running:
            elapsed = int(time.time() - getattr(self, 'start_time', time.time()))
            self.status_var.set(f'正在处理... {elapsed} 秒')
            self.root.after(100, self._poll)


def gui_available():
    """Linux 无 DISPLAY / 未安装 tkinter 时自动回退命令行。"""
    if tk is None:
        return False
    if sys.platform.startswith('linux'):
        if not os.environ.get('DISPLAY') and not os.environ.get('WAYLAND_DISPLAY'):
            return False
    return True


def main_cli(argv=None):
    """无图形环境下的命令行回退，参数与原脚本保持一致。"""
    import argparse

    parser = argparse.ArgumentParser(description='题库处理（无图形界面时使用）')
    parser.add_argument('--no-gui', action='store_true', help='强制使用命令行模式')
    parser.add_argument('--merge-only', action='store_true', help='仅合并保存目录下的 *.sql，不重新处理题库')
    parser.add_argument('--file_path_read', type=str, default=DEFAULT_READ_DIR, help='题库文件路径')
    parser.add_argument('--domain_names', type=str, default=DEFAULT_DOMAIN_NAMES, help='领域类型')
    parser.add_argument('--question_types', type=str, default=DEFAULT_QUESTION_TYPES, help='题库类型')
    parser.add_argument('--seq_id', type=int, default=DEFAULT_SEQ_ID, help='题库起始编号')
    parser.add_argument('--question_number', type=int, default=DEFAULT_QUESTION_NUMBER, help='题库起始题号（兼容参数）')
    parser.add_argument('--file_path_save', type=str, default=DEFAULT_SAVE_DIR, help='题库保存路径')
    parser.add_argument('--table_name', type=str, default=DEFAULT_TABLE_NAME, help='题库表名')
    parser.add_argument('--chunk_size', type=int, default=DEFAULT_CHUNK_SIZE, help='sql文件分块大小')
    parser.add_argument('--zip_password', type=str, default=DEFAULT_ZIP_PASSWORD,
                        help='合并 SQL 加密 zip 的密码（留空则不生成压缩包）')
    args = parser.parse_args(argv)
    if args.merge_only:
        save_dir = os.path.normpath(args.file_path_save)
        merged_normal, merged_dedup = merge_sql_files(save_dir)
        zip_sql_files((merged_normal, merged_dedup), args.zip_password)
        return
    run_processing(build_params(
        args.file_path_read, args.domain_names, args.question_types, args.seq_id,
        args.question_number, args.file_path_save, args.table_name, args.chunk_size,
        args.zip_password))


if __name__ == '__main__':
    # 避免 Windows 控制台编码导致中文日志报错
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    if '--no-gui' in sys.argv or '--merge-only' in sys.argv:
        main_cli()
    elif not gui_available():
        print('提示：当前 Python 不支持 tkinter，图形界面不可用。')
        print('请使用带 tkinter 的 Python（如 C:\\Python311\\python.exe）运行；')
        print('或加 --no-gui 并显式传入参数。')
        main_cli(['--help'])
    else:
        root = tk.Tk()
        QuestionBankApp(root)
        root.mainloop()
