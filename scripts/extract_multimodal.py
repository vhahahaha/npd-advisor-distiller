#!/usr/bin/env python3
"""将多模态材料（Word/PDF/图片/录音/HTML）预处理为统一的消息 JSON。

用法: python extract_multimodal.py <输入文件或目录> "<发送者名称>" [--output <输出.json>]

输出 JSON 格式：
  [{"sender": "<发送者>", "content": "<文本>", "timestamp": "", "source": "<原始文件名>", "source_type": "pdf|docx|image|audio|html"}]

依赖（按需安装）：
  - Word: pip install python-docx
  - PDF: pip install PyMuPDF
  - HTML: pip install beautifulsoup4
  - 图片 OCR: pip install paddlepaddle paddleocr
  - 音频转写: pip install openai-whisper
"""

import argparse
import json
import os
import sys
from pathlib import Path


def extract_docx(filepath):
    """从 Word 文档提取文本"""
    try:
        from docx import Document
    except ImportError:
        print("错误：未安装 python-docx，请运行 pip install python-docx")
        sys.exit(1)

    doc = Document(filepath)
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def extract_html(filepath):
    """从 HTML 文件提取可见文本"""
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        print("错误：未安装 BeautifulSoup4，请运行 pip install beautifulsoup4")
        sys.exit(1)

    with open(filepath, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')

    # 移除 script/style 等无关标签
    for tag in soup(['script', 'style', 'noscript', 'iframe']):
        tag.decompose()

    text = soup.get_text(separator='\n')
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def extract_pdf(filepath):
    """从 PDF 提取文本"""
    try:
        import fitz
    except ImportError:
        print("错误：未安装 PyMuPDF，请运行 pip install PyMuPDF")
        sys.exit(1)

    doc = fitz.open(filepath)
    texts = []
    for page in doc:
        text = page.get_text().strip()
        if text:
            texts.append(text)
    return "\n".join(texts)


def extract_image(filepath):
    """从图片 OCR 提取文本"""
    try:
        from paddleocr import PaddleOCR
    except ImportError:
        print("错误：未安装 PaddleOCR，请运行 pip install paddlepaddle paddleocr")
        sys.exit(1)

    ocr = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
    result = ocr.ocr(filepath, cls=True)
    texts = []
    if result and result[0]:
        for line in result[0]:
            texts.append(line[1][0])
    return "\n".join(texts)


def extract_audio(filepath):
    """使用 Whisper 转写音频"""
    try:
        import whisper
    except ImportError:
        print("错误：未安装 openai-whisper，请运行 pip install openai-whisper")
        sys.exit(1)

    print(f"正在转写音频（可能需要下载模型）：{filepath}")
    model = whisper.load_model("base")
    result = model.transcribe(filepath, language="zh")
    return result.get("text", "").strip()


def detect_source_type(filepath):
    """根据后缀判断来源类型"""
    ext = Path(filepath).suffix.lower()
    mapping = {
        ".docx": "docx",
        ".pdf": "pdf",
        ".html": "html",
        ".htm": "html",
        ".png": "image",
        ".jpg": "image",
        ".jpeg": "image",
        ".bmp": "image",
        ".mp3": "audio",
        ".m4a": "audio",
        ".wav": "audio",
        ".mp4": "audio",
    }
    return mapping.get(ext)


def extract_file(filepath):
    """根据文件类型调用对应的提取函数"""
    source_type = detect_source_type(filepath)
    if source_type == "docx":
        return extract_docx(filepath), source_type
    if source_type == "pdf":
        return extract_pdf(filepath), source_type
    if source_type == "html":
        return extract_html(filepath), source_type
    if source_type == "image":
        return extract_image(filepath), source_type
    if source_type == "audio":
        return extract_audio(filepath), source_type
    raise ValueError(f"不支持的文件类型: {filepath}")


def split_messages(text, source, source_type, sender, max_length=500):
    """将长文本按段落拆分为多条消息"""
    messages = []
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]

    current_content = ""
    for para in paragraphs:
        if len(current_content) + len(para) > max_length and current_content:
            messages.append({
                "sender": sender,
                "content": current_content.strip(),
                "timestamp": "",
                "source": source,
                "source_type": source_type,
            })
            current_content = para
        else:
            current_content += "\n" + para if current_content else para

    if current_content.strip():
        messages.append({
            "sender": sender,
            "content": current_content.strip(),
            "timestamp": "",
            "source": source,
            "source_type": source_type,
        })

    return messages


def process_path(input_path, sender, output_path, max_length=500):
    """处理单个文件或整个目录"""
    input_path = Path(input_path)
    all_messages = []

    if input_path.is_file():
        files = [input_path]
    elif input_path.is_dir():
        files = sorted([
            p for p in input_path.iterdir()
            if p.is_file() and detect_source_type(p)
        ])
    else:
        print(f"错误：路径不存在 {input_path}")
        sys.exit(1)

    for filepath in files:
        source_type = detect_source_type(filepath)
        if not source_type:
            continue

        print(f"处理中 [{source_type}]: {filepath}")
        try:
            text, source_type = extract_file(str(filepath))
            messages = split_messages(text, filepath.name, source_type, sender, max_length)
            all_messages.extend(messages)
            print(f"  提取 {len(messages)} 条消息")
        except Exception as e:
            print(f"  失败: {e}")

    # 保存结果
    output_path = Path(output_path)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_messages, f, ensure_ascii=False, indent=2)
    print(f"\n已保存 {len(all_messages)} 条消息到: {output_path}")

    # 同时保存纯文本
    txt_path = output_path.with_suffix(".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        for msg in all_messages:
            f.write(f"[{msg['source_type']}] {msg['content']}\n")
    print(f"纯文本已保存: {txt_path}")


def main():
    parser = argparse.ArgumentParser(description="多模态材料预处理为消息 JSON")
    parser.add_argument("input", help="输入文件或目录")
    parser.add_argument("sender", help="发送者名称（如：导师）")
    parser.add_argument("--output", "-o", default="multimodal_messages.json", help="输出 JSON 路径")
    parser.add_argument("--max-length", type=int, default=500, help="单条消息最大长度")
    args = parser.parse_args()

    process_path(args.input, args.sender, args.output, args.max_length)


if __name__ == "__main__":
    main()
