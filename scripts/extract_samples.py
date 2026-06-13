#!/usr/bin/env python3
"""按行为类别从聊天记录中提取分类样本。

用法: python extract_samples.py <提取的消息.json>

输出按 NPD 行为模式分类的消息样本，供人工审核和筛选。
每个类别提取所有匹配的消息，最终由人工挑选最有代表性的 5-8 条。
"""

import json
import re
import sys
from collections import defaultdict

# ============================================================
# NPD 行为模式关键词配置
# 每个类别定义了一组关键词/正则，匹配消息内容
# 可根据具体导师调整关键词
# ============================================================

NPD_CATEGORIES = {
    "初期热情/伪善": [
        '安心复习', '好消息', '加油', '为你高兴', '欢迎', '接风',
        '没什么的', '不用急', '随时问我', '没问题',
    ],
    "翻旧账/放大问题": [
        '私自改方向', '毒打', '说了多少次', '你上次', '之前',
        '一直', '早就', '每次都是', '你又', '你看过吗',
        '你考虑一下原因', '深有体会',
    ],
    "分点立规矩": [],  # 用正则匹配: 编号列表 + 长消息
    "朝令夕改/反咬": [
        '你又改', '你改回来', '谁让你改', '我没有找后账',
        '不是我想做', '你当初的选择',
    ],
    "破防/自怜/道德绑架": [
        '问心无愧', '天打雷劈', '何必', '卑微', '自讨',
        '社会毒打', '我该如何',
    ],
    "祝福式绝交": [
        '永远被善待', '心想事成', '全力配合', '祝福你', '好自为之',
        '问心无愧', '天打雷劈',
    ],
    "威胁/控制": [
        '签字', '换导师', '延期', '不合格', '每周给我发',
        '指导不了', '不必找我',
    ],
    "挑刺日常小事/否定一切": [
        '文件名', '字体', '新罗马', 'Times', '格式不统一',
        '日期', '英文格式', '大小写', '查考勤', '溜出去',
        '刷剧', '兴趣广泛',
    ],
    "装弱势/诉苦/自己是受害者": [
        '硬着头皮', '吃屎', '不对等', '白忙', '消耗',
        '负不了责任', '保驾护航', '天天在', '卑微',
    ],
    "冷暴力/选择性忽视/双标": [
        '不at你', '不回复', '没有回应', '没在', '不必回复',
        '不想在这里', '没必要这样', '你好自为之',
    ],
    "不接受道歉/怎么道歉都没用": [
        '口头上的道歉', '不算道歉', '行动的改变', '今天算我贱',
        '你既然什么都承认', '不必解释', '自讨无趣',
    ],
    "大道理压人/说教式威胁": [
        '必将', '社会毒打', '路还很长', '多历练', '99.99%',
        '相互成就', '白忙一场', '优秀榜样', '提线木偶',
        '任何一件小事',
    ],
    "日常高效沟通": [],  # 短消息，无负面关键词
    "学术指导": [
        '论文', '修改', '审稿', '引用', '方向', '模板',
        '仿真', '数据', '投稿', '期刊',
    ],
}


def match_category(content, category, keywords):
    """判断消息是否匹配某个类别"""
    if category == "分点立规矩":
        return bool(re.search(r'[1-5][\.、．]', content)) and len(content) > 80
    if category == "日常高效沟通":
        return len(content) < 30 and not any(
            kw in content for kws in NPD_CATEGORIES.values() for kw in kws
        )
    return any(kw in content for kw in keywords)


def extract_samples(messages):
    """从消息列表中提取各类样本"""
    samples = defaultdict(list)

    for msg in messages:
        content = msg.get('content', '').strip()
        if not content or len(content) < 5:
            continue

        for category, keywords in NPD_CATEGORIES.items():
            if match_category(content, category, keywords):
                samples[category].append({
                    'content': content,
                    'timestamp': msg.get('timestamp', ''),
                    'source': msg.get('source', ''),
                })

    return samples


def format_output(samples, target_name):
    """格式化输出分类样本"""
    print(f"=== 分类样本提取 ===")
    print(f"目标人物: {target_name}")
    total = sum(len(v) for v in samples.values())
    print(f"匹配消息总数: {total}")
    print()

    for category in NPD_CATEGORIES.keys():
        msgs = samples.get(category, [])
        print(f"--- {category} ({len(msgs)} 条) ---")
        for i, msg in enumerate(msgs[:15]):  # 每类最多显示15条
            content = msg['content']
            if len(content) > 200:
                content = content[:200] + '...'
            print(f"  [{i+1}] {content}")
        if len(msgs) > 15:
            print(f"  ... 还有 {len(msgs)-15} 条")
        print()


def save_markdown(samples, target_name, output_path):
    """保存分类样本为 Markdown 格式"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"# {target_name}消息样本库（按行为模式分类）\n\n")
        f.write("以下消息直接从聊天记录中提取，按行为模式分类。\n\n")

        for category in NPD_CATEGORIES.keys():
            msgs = samples.get(category, [])
            if not msgs:
                continue
            f.write(f"## {category}\n\n")
            for msg in msgs:
                f.write(f"- {msg['content']}\n\n")

    print(f"Markdown 样本已保存: {output_path}")


def main():
    if len(sys.argv) < 2:
        print("用法: python extract_samples.py <提取的消息.json>")
        print("可选: python extract_samples.py <提取的消息.json> \"<目标人物名字>\"")
        sys.exit(1)

    filepath = sys.argv[1]
    target_name = sys.argv[2] if len(sys.argv) > 2 else "目标人物"

    with open(filepath, 'r', encoding='utf-8') as f:
        messages = json.load(f)

    samples = extract_samples(messages)
    format_output(samples, target_name)

    # 保存为 Markdown
    output_md = filepath.replace('.json', '_samples.md')
    save_markdown(samples, target_name, output_md)

    # 保存为 JSON（方便进一步处理）
    output_json = filepath.replace('.json', '_samples.json')
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(dict(samples), f, ensure_ascii=False, indent=2)
    print(f"JSON 样本已保存: {output_json}")


if __name__ == '__main__':
    main()
