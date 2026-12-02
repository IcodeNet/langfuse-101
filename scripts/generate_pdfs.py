#!/usr/bin/env python3
"""
Generate PDFs from markdown source files.
Converts markdown to HTML with styled CSS, then renders to PDF using wkhtmltopdf.
"""

import os
import re
import subprocess
from html import escape
from pathlib import Path

import markdown

AUTHOR = "Byron Thanopoulos"

# Define markdown sources and output PDF paths
SOURCES = [
    {
        "markdown": "LLM-Evaluations-Score-taxonomy.md",
        "pdf": "LLM Evaluations: Score-taxonomy.pdf",
        "title": "Score Taxonomy for Agent Quality, Feedback, and Risk Review",
    },
    {
        "markdown": "LLM-Evaluations-A-Strategic-Guide-for-Product-&-Delivery-Managers.md",
        "pdf": "LLM Evaluations: A Strategic Guide for Product & Delivery Managers.pdf",
        "title": "LLM Evaluations: A Strategic Guide for Product & Delivery Managers",
    },
]

# CSS styling for PDFs - matching original Score Taxonomy design
# Card-based layout, blue accents, subtle gray backgrounds
PDF_CSS = """
<style>
  * {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  html, body {
    font-family: 'Inter', 'Aptos', 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
    line-height: 1.6;
    color: #223047;
    background: #f4f6f9;
    font-size: 10.5pt;
  }

  body {
    padding: 18pt 18pt 18pt;
    max-width: 100%;
  }

  .pdf-page-header,
  .pdf-page-footer {
    position: fixed;
    left: 0;
    right: 0;
    color: #64748b;
    background: #f4f6f9;
    font-weight: 700;
    z-index: 10;
  }

  .pdf-page-header {
    top: 0;
    border-bottom: 1px solid #d8e0ea;
    padding: 0 0 4pt;
    font-size: 8pt;
    letter-spacing: 0.04em;
    text-transform: uppercase;
  }

  .pdf-page-header span {
    display: block;
    margin-top: 1pt;
    font-size: 7.2pt;
    letter-spacing: 0.02em;
    text-transform: none;
  }

  .pdf-page-footer {
    bottom: 0;
    border-top: 1px solid #d8e0ea;
    padding: 5pt 0 0;
    text-align: center;
    font-size: 7.4pt;
  }

  h1 {
    font-size: 22pt;
    font-weight: 700;
    color: #1f2f46;
    margin-top: 0;
    margin-bottom: 16pt;
    letter-spacing: -0.3pt;
  }

  .document-byline {
    display: inline-block;
    margin: 0 0 12pt;
    border: 1px solid #cfdbe9;
    border-radius: 999pt;
    background: #edf3fa;
    padding: 4pt 10pt;
    color: #334e72;
    font-size: 9.4pt;
    font-weight: 700;
    letter-spacing: 0.12pt;
  }

  .pdf-section {
    page-break-before: always;
    break-before: page;
    margin: 0;
    padding: 0;
  }

  .pdf-section-first {
    page-break-before: auto;
    break-before: auto;
  }

  h2 {
    font-size: 12.5pt;
    font-weight: 700;
    color: #1f2f46;
    margin-top: 0;
    margin-bottom: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.45pt;
  }

  h3 {
    font-size: 12pt;
    font-weight: 600;
    color: #2a3f5f;
    margin-top: 14pt;
    margin-bottom: 8pt;
  }

  h4 {
    font-size: 11pt;
    font-weight: 600;
    color: #355075;
    margin-top: 10pt;
    margin-bottom: 6pt;
  }

  p, ul, ol, table, blockquote, pre {
    background: #ffffff;
    border: 1px solid #dbe2eb;
    border-radius: 12pt;
    padding: 8pt 10pt;
    margin-bottom: 8pt;
    page-break-inside: avoid;
    break-inside: avoid;
  }

  p {
    color: #3f5168;
  }

  ul, ol {
    margin-left: 0;
  }

  ul {
    list-style: none;
  }

  ul li {
    display: inline-block;
    margin: 0 6pt 6pt 0;
    padding: 3pt 8pt;
    border-radius: 999pt;
    border: 1px solid #cfdbe9;
    background: #edf3fa;
    color: #334e72;
    font-family: 'SFMono-Regular', 'Consolas', 'Monaco', monospace;
    font-size: 9pt;
    font-weight: 600;
    letter-spacing: 0.1pt;
  }

  ol {
    list-style-position: inside;
  }

  ol li {
    margin-bottom: 5pt;
    color: #3f5168;
  }

  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    font-size: 9.7pt;
    padding: 0;
    overflow: hidden;
    page-break-inside: auto;
  }

  thead {
    display: table-header-group;
  }

  tr {
    page-break-inside: avoid;
    break-inside: avoid;
  }

  th {
    background: #edf2f8;
    border-bottom: 1px solid #d8e0ea;
    padding: 9pt 8pt;
    font-weight: 700;
    color: #2b3f5e;
    text-align: left;
    font-size: 9.2pt;
    text-transform: uppercase;
    letter-spacing: 0.35pt;
  }

  td {
    border-bottom: 1px solid #ebf0f6;
    border-right: 1px solid #ebf0f6;
    padding: 8pt;
    color: #3f5168;
    vertical-align: top;
    background: #ffffff;
  }

  td:last-child {
    border-right: none;
  }

  tr:last-child td {
    border-bottom: none;
  }

  blockquote {
    border-left: 4px solid #94b0cf;
    color: #3d516e;
    font-style: normal;
    background: #f4f8fc;
  }

  code {
    background: #edf3fa;
    border: 1px solid #cedbe9;
    padding: 2pt 6pt;
    border-radius: 999pt;
    font-family: 'SFMono-Regular', 'Consolas', 'Monaco', monospace;
    font-size: 8.8pt;
    color: #304d71;
    font-weight: 600;
  }

  ul li code {
    background: none;
    border: none;
    padding: 0;
    border-radius: 0;
    font-family: inherit;
    font-size: inherit;
    color: inherit;
    font-weight: inherit;
  }

  pre {
    background: #f7f9fc;
    border: 1px solid #dbe3ec;
    border-radius: 10pt;
    overflow-x: auto;
    font-family: 'SFMono-Regular', 'Consolas', 'Monaco', monospace;
    font-size: 8.4pt;
    line-height: 1.5;
  }

  pre code {
    background: none;
    border: none;
    padding: 0;
    border-radius: 0;
    font-size: 8.4pt;
    color: #2b3f5e;
    font-weight: 500;
  }

  strong {
    font-weight: 700;
    color: #263a57;
  }

  em {
    font-style: italic;
    color: #4b607d;
  }

  a {
    color: #2f5f96;
    text-decoration: underline;
  }

  hr {
    border: none;
    border-top: 1px solid #dce3ec;
    margin: 18pt 0;
  }

  @page {
    margin: 18mm 12mm 17mm;
  }
</style>
"""


def add_document_structure(html_content):
    """Add byline and page-wrapped major sections to rendered markdown HTML."""
    html_content = re.sub(
        r"(</h1>)",
        rf"\1\n<p class=\"document-byline\">Author: {escape(AUTHOR)}</p>",
        html_content,
        count=1,
    )

    parts = re.split(r"(<h2\b[^>]*>.*?</h2>)", html_content, flags=re.DOTALL)
    if len(parts) == 1:
        return html_content

    structured = [parts[0]]
    for index in range(1, len(parts), 2):
        heading = parts[index]
        section_body = parts[index + 1] if index + 1 < len(parts) else ""
        section_class = "pdf-section pdf-section-first" if index == 1 else "pdf-section"
        structured.append(
            f'<section class="{section_class}">\n{heading}\n{section_body}\n</section>'
        )

    return "\n".join(structured)


def render_page_chrome(title):
    """Render fixed header/footer elements that wkhtmltopdf repeats on pages."""
    escaped_title = escape(title)
    return f"""
    <div class="pdf-page-header">
      {escaped_title}
    </div>
    <div class="pdf-page-footer">Langfuse evaluation course materials</div>
"""


def markdown_to_html(markdown_file):
    """Convert markdown file to HTML."""
    with open(markdown_file, "r", encoding="utf-8") as f:
        md_content = f.read()

    # Parse markdown with table and fenced code extensions
    html_content = markdown.markdown(
        md_content, extensions=["tables", "fenced_code", "sane_lists"]
    )

    return add_document_structure(html_content)


def generate_pdf(markdown_file, pdf_file, title):
    """Generate PDF from markdown via HTML."""
    print(f"Processing: {markdown_file} → {pdf_file}")

    # Convert markdown to HTML
    html_body = markdown_to_html(markdown_file)

    # Wrap in full HTML document with CSS
    full_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    {PDF_CSS}
</head>
<body>
  {render_page_chrome(title)}
    {html_body}
</body>
</html>
"""

    temp_html = f"/tmp/{Path(pdf_file).stem}.html"
    with open(temp_html, "w", encoding="utf-8") as f:
        f.write(full_html)

    cmd = [
        "wkhtmltopdf",
        "--enable-local-file-access",
        "--margin-top",
        "10mm",
        "--margin-bottom",
        "10mm",
        "--margin-left",
        "10mm",
        "--margin-right",
        "10mm",
        temp_html,
        pdf_file,
    ]

    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"✓ Generated: {pdf_file}")
    except subprocess.CalledProcessError as e:
        print(f"✗ Error generating {pdf_file}:")
        print(e.stderr)
        raise


def main():
    """Generate all PDFs."""
    os.chdir("/home/byron/langfuse-course")

    print("Generating PDFs from markdown sources...\n")

    for source in SOURCES:
        generate_pdf(source["markdown"], source["pdf"], source["title"])

    print("\n✓ All PDFs generated successfully!")


if __name__ == "__main__":
    main()
