#!/usr/bin/env python3
"""从聊天记录导出目录中提取指定人物的所有消息。

用法: python extract_messages.py <目录路径> "<人物名字>"

支持的 JSON 结构（兼容多种导出工具的字段名）:

  {"messages": [{"sender": "xxx", "content": "yyy", "timestamp": "zzz"}]}

  字段名映射:
    发送者: sender / from / talker / nickName / nickname / user
    内容:   content / msg / text / message / strContent
    时间:   timestamp / time / createTime / date / datetime

  只要你的 JSON 文件中包含以上任意一个字段名，本工具都能正确识别。

合规提示：本脚本仅处理用户已合法拥有的聊天记录导出文件，不提供任何平台
数据破解、解密或绕过安全措施的功能。
"""

import json
import os
import sys
from pathlib import Path


def find_json_files(directory):
    """递归查找目录下所有 JSON 文件"""
    result = []
    for root, _, files in os.walk(directory):
        for f in files:
            if f.endswith('.json'):
                result.append(os.path.join(root, f))
    return sorted(result)


def load_messages(filepath):
    """加载单个 JSON 文件的消息列表，兼容多种结构"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return []

    # 兼容不同的 JSON 结构
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ['messages', 'msgs', 'data', 'records']:
            if key in data and isinstance(data[key], list):
                return data[key]
    return []


def get_sender(msg):
    """从消息中提取发送者，兼容不同字段名"""
    for key in ['sender', 'from', 'talker', 'nickName', 'nickname', 'user']:
        if key in msg:
            return str(msg[key]).strip()
    return ''


def get_content(msg):
    """从消息中提取内容"""
    for key in ['content', 'msg', 'text', 'message', 'strContent']:
        if key in msg:
            return str(msg[key]).strip()
    return ''


def get_timestamp(msg):
    """从消息中提取时间戳"""
    for key in ['timestamp', 'time', 'createTime', 'date', 'datetime']:
        if key in msg:
            return str(msg[key]).strip()
    return ''


def extract_messages(directory, target_name):
    """从目录中所有 JSON 文件提取目标人物的消息"""
    messages = []
    file_stats = []

    for filepath in find_json_files(directory):
        all_msgs = load_messages(filepath)
        if not all_msgs:
            continue

        filename = Path(filepath).stem
        count = 0
        for msg in all_msgs:
            sender = get_sender(msg)
            if target_name.lower() in sender.lower():
                messages.append({
                    'content': get_content(msg),
                    'timestamp': get_timestamp(msg),
                    'source': filename,
                    'sender': sender,
                })
                count += 1

        if count > 0:
            file_stats.append((filename, count))

    return messages, file_stats


def main():
    if len(sys.argv) < 3:
        print("用法: python extract_messages.py <目录路径> \"<人物名字>\"")
        sys.exit(1)

    directory = sys.argv[1]
    target_name = sys.argv[2]

    if not os.path.isdir(directory):
        print(f"错误: 目录 '{directory}' 不存在")
        sys.exit(1)

    messages, file_stats = extract_messages(directory, target_name)

    if not messages:
        print(f"未找到来自 '{target_name}' 的消息")
        sys.exit(0)

    # 输出统计
    print(f"=== 提取完成 ===")
    print(f"目标人物: {target_name}")
    print(f"消息总数: {len(messages)}")
    print(f"来源文件数: {len(file_stats)}")
    print()
    print("各文件消息数:")
    for name, count in file_stats:
        print(f"  {name}: {count} 条")

    # 保存提取的消息
    output_dir = Path(directory)
    output_json = output_dir / f'extracted_{target_name}.json'
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)
    print(f"\n消息已保存: {output_json}")

    # 保存纯文本（每行一条消息）
    output_txt = output_dir / f'extracted_{target_name}.txt'
    with open(output_txt, 'w', encoding='utf-8') as f:
        for msg in messages:
            content = msg['content']
            if content:
                f.write(f"{content}\n")
    print(f"纯文本已保存: {output_txt}")

    # 保存带时间线的版本
    output_timeline = output_dir / f'extracted_{target_name}_timeline.txt'
    with open(output_timeline, 'w', encoding='utf-8') as f:
        for msg in messages:
            ts = msg['timestamp']
            content = msg['content']
            source = msg['source']
            if content:
                f.write(f"[{ts}] [{source}] {content}\n")
    print(f"时间线已保存: {output_timeline}")


if __name__ == '__main__':
    main()
