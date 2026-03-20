# PDF Toolkit Skill

一个实用的 PDF 文档处理工具包，专为 AI 编码助手（如 Gemini、Claude Code 等）设计的 Skill。

## ✨ 功能

| 功能 | 描述 | 脚本 |
|------|------|------|
| 📦 **PDF压缩** | 通过重新压缩图片、清理元数据来减小 PDF 文件大小 | `scripts/compress_pdf.py` |
| 📝 **PDF转Word** | 将 PDF 转为可编辑的 Word 文档，支持布局保留和 OCR 文字识别两种模式 | `scripts/pdf_to_word.py` |
| ✂️ **章节提取** | 从 PDF 中截取指定的章节、部分或页面范围 | `scripts/extract_chapters.py` |

## 🚀 快速开始

### 安装依赖

```bash
python3 -m venv /tmp/pdfenv
source /tmp/pdfenv/bin/activate
pip install -r requirements.txt
```

### PDF 压缩

```bash
python3 scripts/compress_pdf.py input.pdf output.pdf --quality 70
```

### PDF 转 Word

```bash
# 自动检测模式（推荐）
python3 scripts/pdf_to_word.py input.pdf output.docx

# 强制 OCR 模式（扫描件）
python3 scripts/pdf_to_word.py input.pdf output.docx --mode ocr

# 布局保留模式
python3 scripts/pdf_to_word.py input.pdf output.docx --mode layout
```

### 章节提取

```bash
# 查看文档结构
python3 scripts/extract_chapters.py input.pdf --toc

# 按页码范围提取
python3 scripts/extract_chapters.py input.pdf output.pdf --pages 11-98,99-204

# 按关键词提取
python3 scripts/extract_chapters.py input.pdf output.pdf --parts "第一部分,第二部分"

# 预览页面（生成图片到 /tmp/）
python3 scripts/extract_chapters.py input.pdf --preview-pages 1,2,3,4,5
```

## 📦 作为 AI Skill 使用

将本仓库 clone 到你的 skill 目录：

```bash
# 对于 Gemini
git clone https://github.com/tianqin0414/pdf-toolkit.git .agent/skills/pdf-toolkit

# 对于 Claude Code
git clone https://github.com/tianqin0414/pdf-toolkit.git .claude/skills/pdf-toolkit
```

AI 助手会自动读取 `SKILL.md` 并了解如何使用这些工具。

## 🔧 依赖说明

| 库 | 用途 |
|---|------|
| `pypdf` | PDF 读写、页面提取 |
| `PyMuPDF` (fitz) | PDF 渲染、图片提取、压缩 |
| `Pillow` | 图片处理 |
| `python-docx` | 生成 Word 文档 |
| `pdf2docx` | 布局保留的 PDF→Word 转换 |
| `easyocr` | OCR 文字识别（中/英文） |

## 📋 特别说明

- **中文优先**：OCR 默认配置为简体中文 + 英文
- **扫描件支持**：自动检测 PDF 类型，扫描件自动切换到 OCR 模式
- **大文件友好**：OCR 处理时每 50 页自动保存中间结果，防止意外丢失
- **CPU 运行**：不需要 GPU，在普通电脑上即可运行（OCR 约 7 秒/页）

## 📄 License

MIT
