#!/usr/bin/env python3
"""对提取的消息进行统计分析。

用法: python analyze_messages.py <提取的消息.json>

分析项：消息长度分布、表情频率、语气词频率、高频词、标点特征。
"""

import json
import re
import sys
from collections import Counter


# 中文停用词（高频但无分析价值的词）
STOPWORDS = {
    '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一',
    '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着',
    '没有', '看', '好', '自己', '这', '他', '她', '它', '们', '那', '些',
    '为', '什么', '可以', '这个', '那个', '没', '被', '把', '让', '给',
    '从', '向', '对', '以', '用', '而', '但', '如果', '因为', '所以',
    '虽然', '但是', '然后', '或者', '而且', '已经', '可能', '应该',
    '还是', '比较', '不是', '就是', '只是', '还有', '以及', '等',
}


def analyze_messages(messages):
    """对消息列表进行全面统计分析"""
    contents = [m['content'] for m in messages if m.get('content')]

    if not contents:
        return None

    # === 消息长度分布 ===
    lengths = [len(c) for c in contents]
    under_50 = sum(1 for l in lengths if l < 50)
    under_100 = sum(1 for l in lengths if l < 100)
    over_200 = sum(1 for l in lengths if l >= 200)
    over_500 = sum(1 for l in lengths if l >= 500)

    # === 表情频率 ===
    all_emojis = re.findall(r'\[([^\]]+)\]', ' '.join(contents))
    emoji_counts = Counter(all_emojis)

    # === 语气词频率 ===
    tone_words = ['吧', '嘛', '呢', '啊', '哈', '呀', '哦', '嗯', '噢', '呗', '啦']
    tone_counts = {}
    for w in tone_words:
        count = sum(c.count(w) for c in contents)
        if count > 0:
            tone_counts[w] = count

    # === 高频词（简单分词）===
    all_words = []
    for c in contents:
        # 移除聊天表情标记
        cleaned = re.sub(r'\[[^\]]+\]', '', c)
        # 按非汉字非字母分割
        words = re.findall(r'[\u4e00-\u9fff]{2,}|[a-zA-Z]{3,}', cleaned)
        all_words.extend([w for w in words if w not in STOPWORDS and len(w) >= 2])
    word_counts = Counter(all_words)

    # === 标点特征 ===
    multi_question = len(re.findall(r'[？?]{2,}', ' '.join(contents)))
    multi_exclaim = len(re.findall(r'[！!]{2,}', ' '.join(contents)))

    # === 结构性特征 ===
    numbered_lists = sum(
        1 for c in contents
        if re.search(r'[1-5][\.、．]', c) and len(c) > 50
    )
    at_all = sum(1 for c in contents if '@所有人' in c or '@all' in c.lower())
    long_messages = sum(1 for c in contents if len(c) > 200)

    return {
        'total_messages': len(contents),
        'length_stats': {
            'min': min(lengths),
            'max': max(lengths),
            'avg': round(sum(lengths) / len(lengths), 1),
            'under_50': f"{under_50} ({round(under_50/len(lengths)*100)}%)",
            'under_100': f"{under_100} ({round(under_100/len(lengths)*100)}%)",
            'over_200': over_200,
            'over_500': over_500,
        },
        'emoji_top20': emoji_counts.most_common(20),
        'tone_words': dict(sorted(tone_counts.items(), key=lambda x: -x[1])),
        'word_top30': word_counts.most_common(30),
        'punctuation': {
            'multi_question_marks': multi_question,
            'multi_exclamation': multi_exclaim,
        },
        'structural': {
            'numbered_lists': numbered_lists,
            'at_all': at_all,
            'long_messages': long_messages,
        }
    }


def format_output(stats):
    """格式化输出统计结果"""
    if not stats:
        print("没有可分析的消息")
        return

    print(f"=== 消息统计分析 ===")
    print(f"消息总数: {stats['total_messages']}")

    print(f"\n--- 消息长度分布 ---")
    ls = stats['length_stats']
    print(f"  最短: {ls['min']} 字")
    print(f"  最长: {ls['max']} 字")
    print(f"  平均: {ls['avg']} 字")
    print(f"  <50字: {ls['under_50']}")
    print(f"  <100字: {ls['under_100']}")
    print(f"  >200字: {ls['over_200']} 条")
    print(f"  >500字: {ls['over_500']} 条")

    print(f"\n--- 表情 Top 20 ---")
    for emoji, count in stats['emoji_top20']:
        print(f"  [{emoji}]: {count} 次")

    print(f"\n--- 语气词 ---")
    for word, count in stats['tone_words'].items():
        print(f"  {word}: {count} 次")

    print(f"\n--- 高频词 Top 30 ---")
    for word, count in stats['word_top30']:
        print(f"  {word}: {count} 次")

    print(f"\n--- 标点特征 ---")
    p = stats['punctuation']
    print(f"  连续问号(??+): {p['multi_question_marks']} 次")
    print(f"  连续感叹号(!!+): {p['multi_exclamation']} 次")

    print(f"\n--- 结构性特征 ---")
    s = stats['structural']
    print(f"  编号列表消息(1. 2. 3.): {s['numbered_lists']} 条")
    print(f"  @所有人/群公告: {s['at_all']} 条")
    print(f"  长消息(>200字): {s['long_messages']} 条")


def main():
    if len(sys.argv) < 2:
        print("用法: python analyze_messages.py <提取的消息.json>")
        sys.exit(1)

    filepath = sys.argv[1]
    with open(filepath, 'r', encoding='utf-8') as f:
        messages = json.load(f)

    stats = analyze_messages(messages)
    format_output(stats)

    # 保存统计结果为 JSON
    output_path = filepath.replace('.json', '_stats.json')
    # Counter 不可序列化，转换
    if stats:
        stats['emoji_top20'] = stats['emoji_top20']
        stats['word_top30'] = stats['word_top30']
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(f"\n统计结果已保存: {output_path}")


if __name__ == '__main__':
    main()
