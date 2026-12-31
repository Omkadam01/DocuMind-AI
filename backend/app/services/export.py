"""
Artifact export services for Markdown, plain text, CSV, PDF, and DOCX.
Uses reportlab for PDF (with pure-PDF fallback) and pure-stdlib valid OpenXML
for DOCX so exports work cleanly even without heavy optional native libraries.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from typing import Dict, List, Sequence
from xml.sax.saxutils import escape as xml_escape


def _strip_markdown(md: str) -> str:
    text = re.sub(r"```[\s\S]*?```", lambda m: m.group(0).strip("`"), md)
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = re.sub(r"`(.*?)`", r"\1", text)
    return text.strip()


def format_sources_appendix(citations: Sequence[Dict]) -> str:
    if not citations:
        return ""
    lines = ["", "---", "", "## Sources & Citations", ""]
    for c in citations:
        cid = c.get("id", "?")
        if c.get("kind") == "web":
            lines.append(f"- **[{cid}]** {c.get('title', 'Web source')} — {c.get('url', '')}")
        else:
            lines.append(
                f"- **[{cid}]** `{c.get('filename', 'document')}` (Page {c.get('page_number', '?')})"
            )
    return "\n".join(lines)


def export_markdown(title: str, content: str, citations: Sequence[Dict]) -> bytes:
    full = f"# {title}\n\n{content.strip()}\n{format_sources_appendix(citations)}\n"
    return full.encode("utf-8")


def export_text(title: str, content: str, citations: Sequence[Dict]) -> bytes:
    parts = [title, "=" * max(12, len(title)), "", _strip_markdown(content)]
    if citations:
        parts.extend(["", "Sources & Citations", "-------------------"])
        for c in citations:
            cid = c.get("id", "?")
            if c.get("kind") == "web":
                parts.append(f"[{cid}] {c.get('title', 'Web source')} - {c.get('url', '')}")
            else:
                parts.append(f"[{cid}] {c.get('filename', 'document')} (Page {c.get('page_number', '?')})")
    return ("\n".join(parts) + "\n").encode("utf-8")


def export_csv(title: str, content: str, citations: Sequence[Dict]) -> bytes:
    """Extract Markdown tables if present; otherwise export structured rows."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    table_lines = [ln.strip() for ln in content.splitlines() if ln.strip().startswith("|") and ln.strip().endswith("|")]
    parsed_rows: List[List[str]] = []
    for ln in table_lines:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c or "---") for c in cells):
            continue
        parsed_rows.append(cells)

    if parsed_rows:
        for row in parsed_rows:
            writer.writerow(row)
    else:
        writer.writerow(["Title", "Section", "Content"])
        for idx, para in enumerate([p.strip() for p in content.split("\n\n") if p.strip()], start=1):
            writer.writerow([title, f"Block {idx}", _strip_markdown(para)])

    if citations:
        writer.writerow([])
        writer.writerow(["Citation ID", "Type", "Source", "Page / URL"])
        for c in citations:
            if c.get("kind") == "web":
                writer.writerow([c.get("id", ""), "web", c.get("title", ""), c.get("url", "")])
            else:
                writer.writerow([c.get("id", ""), "document", c.get("filename", ""), f"p.{c.get('page_number', '')}"])

    return buf.getvalue().encode("utf-8-sig")


def _pdf_escape(text: str) -> str:
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_text(text: str, width: int = 86) -> List[str]:
    out: List[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        while len(line) > width:
            split_at = line.rfind(" ", 0, width)
            if split_at <= 0:
                split_at = width
            out.append(line[:split_at])
            line = line[split_at:].lstrip()
        out.append(line)
    return out


def generate_simple_pdf(title: str, body: str, subtitle: str = "DocuMind AI v3.0.0") -> bytes:
    """
    Generate a clean multi-page valid PDF 1.4 document with zero external dependencies.
    Uses ReportLab automatically when installed for richer layout.
    """
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=LETTER, leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.75 * inch, bottomMargin=0.75 * inch)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("DocTitle", parent=styles["Heading1"], fontSize=18, spaceAfter=6, textColor="#0F766E")
        sub_style = ParagraphStyle("DocSub", parent=styles["Normal"], fontSize=9, textColor="#64748B", spaceAfter=14)
        h_style = ParagraphStyle("DocH2", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4, textColor="#0F172A")
        p_style = ParagraphStyle("DocBody", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=5, textColor="#1E293B")

        story = [Paragraph(xml_escape(title), title_style), Paragraph(xml_escape(subtitle), sub_style)]
        for raw_line in body.splitlines():
            s = raw_line.strip()
            if not s:
                story.append(Spacer(1, 5))
            elif s.startswith("### "):
                story.append(Paragraph(xml_escape(s[4:]), h_style))
            elif s.startswith("## "):
                story.append(Paragraph(xml_escape(s[3:]), h_style))
            elif s.startswith("# "):
                story.append(Paragraph(xml_escape(s[2:]), h_style))
            else:
                clean = _strip_markdown(s)
                story.append(Paragraph(xml_escape(clean), p_style))
        doc.build(story)
        return buf.getvalue()
    except Exception:
        pass

    # Pure Python valid PDF 1.4 writer fallback
    lines = [title, subtitle, ""] + _wrap_text(_strip_markdown(body), width=86)
    lines_per_page = 46
    page_chunks = [lines[i : i + lines_per_page] for i in range(0, len(lines), lines_per_page)] or [[title]]

    objects: List[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    kids = []
    page_objs = []
    next_id = 4
    for chunk in page_chunks:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        kids.append(f"{page_id} 0 R")

        stream_cmds = ["BT", "/F1 10 Tf", "50 750 Td", "14 TL"]
        for idx, ln in enumerate(chunk):
            if idx == 0 and chunk is page_chunks[0]:
                stream_cmds.append(f"/F1 15 Tf ({_pdf_escape(ln)}) Tj /F1 10 Tf T*")
            else:
                stream_cmds.append(f"({_pdf_escape(ln)}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

        page_objs.append(
            f"{page_id} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>\nendobj\n".encode("ascii")
        )
        page_objs.append(
            f"{content_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )

    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>\nendobj\n".encode("ascii"))
    objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    objects.extend(page_objs)

    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def export_pdf(title: str, content: str, citations: Sequence[Dict]) -> bytes:
    full_body = content.strip()
    if citations:
        full_body += "\n\n" + format_sources_appendix(citations)
    return generate_simple_pdf(title=title, body=full_body, subtitle="Exported from DocuMind AI v3.0.0 — Evidence-Grounded Report")


def export_docx(title: str, content: str, citations: Sequence[Dict]) -> bytes:
    """Create a valid OpenXML .docx document with styled headings, body text, and citations."""
    paragraphs_xml = [
        f'<w:p><w:pPr><w:spacing w:after="160"/></w:pPr>'
        f'<w:r><w:rPr><w:b/><w:sz w:val="36"/><w:color w:val="0F766E"/></w:rPr>'
        f'<w:t xml:space="preserve">{xml_escape(title)}</w:t></w:r></w:p>',
        '<w:p><w:pPr><w:spacing w:after="240"/></w:pPr>'
        '<w:r><w:rPr><w:i/><w:sz w:val="18"/><w:color w:val="64748B"/></w:rPr>'
        '<w:t xml:space="preserve">Generated by DocuMind AI v3.0.0</w:t></w:r></w:p>',
    ]

    full_text = content.strip()
    if citations:
        full_text += "\n\n" + format_sources_appendix(citations)

    for line in full_text.splitlines():
        s = line.strip()
        if not s:
            paragraphs_xml.append('<w:p><w:pPr><w:spacing w:after="80"/></w:pPr></w:p>')
        elif s.startswith("### "):
            paragraphs_xml.append(
                f'<w:p><w:pPr><w:spacing w:before="160" w:after="60"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:sz w:val="24"/></w:rPr>'
                f'<w:t xml:space="preserve">{xml_escape(_strip_markdown(s[4:]))}</w:t></w:r></w:p>'
            )
        elif s.startswith("## "):
            paragraphs_xml.append(
                f'<w:p><w:pPr><w:spacing w:before="200" w:after="80"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:sz w:val="28"/><w:color w:val="0F766E"/></w:rPr>'
                f'<w:t xml:space="preserve">{xml_escape(_strip_markdown(s[3:]))}</w:t></w:r></w:p>'
            )
        elif s.startswith("# "):
            paragraphs_xml.append(
                f'<w:p><w:pPr><w:spacing w:before="240" w:after="100"/></w:pPr>'
                f'<w:r><w:rPr><w:b/><w:sz w:val="32"/></w:rPr>'
                f'<w:t xml:space="preserve">{xml_escape(_strip_markdown(s[2:]))}</w:t></w:r></w:p>'
            )
        else:
            paragraphs_xml.append(
                f'<w:p><w:pPr><w:spacing w:after="100"/></w:pPr>'
                f'<w:r><w:rPr><w:sz w:val="21"/></w:rPr>'
                f'<w:t xml:space="preserve">{xml_escape(_strip_markdown(s))}</w:t></w:r></w:p>'
            )

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(paragraphs_xml)}<w:sectPr/></w:body></w:document>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '</Relationships>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", document_xml)
    return buf.getvalue()
