#!/usr/bin/env python3
"""Convert all .md files in Tragedies folder to well-formatted PDFs using reportlab."""

import os
import re
import glob
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, black, grey
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle,
    HRFlowable, KeepTogether, ListFlowable, ListItem
)
from reportlab.lib import colors


def create_styles():
    """Create custom paragraph styles for the PDF."""
    styles = getSampleStyleSheet()

    # Title style
    styles.add(ParagraphStyle(
        name='DocTitle',
        parent=styles['Title'],
        fontSize=20,
        leading=24,
        spaceAfter=6,
        textColor=HexColor('#1a1a2e'),
        fontName='Times-Bold',
    ))

    # Subtitle / metadata
    styles.add(ParagraphStyle(
        name='Metadata',
        parent=styles['Normal'],
        fontSize=9,
        leading=12,
        spaceAfter=12,
        textColor=HexColor('#555555'),
        fontName='Times-Italic',
    ))

    # H2 style
    styles.add(ParagraphStyle(
        name='Heading2Custom',
        parent=styles['Heading2'],
        fontSize=16,
        leading=20,
        spaceBefore=18,
        spaceAfter=8,
        textColor=HexColor('#1a1a2e'),
        fontName='Times-Bold',
    ))

    # H3 style
    styles.add(ParagraphStyle(
        name='Heading3Custom',
        parent=styles['Heading3'],
        fontSize=13,
        leading=16,
        spaceBefore=14,
        spaceAfter=6,
        textColor=HexColor('#2d2d44'),
        fontName='Times-Bold',
    ))

    # Body text
    styles.add(ParagraphStyle(
        name='BodyText2',
        parent=styles['Normal'],
        fontSize=10.5,
        leading=15,
        spaceAfter=8,
        fontName='Times-Roman',
        alignment=TA_JUSTIFY,
    ))

    # Bold body text (for **Position**: lines)
    styles.add(ParagraphStyle(
        name='Position',
        parent=styles['Normal'],
        fontSize=10.5,
        leading=15,
        spaceAfter=8,
        fontName='Times-Roman',
        alignment=TA_JUSTIFY,
    ))

    # Blockquote
    styles.add(ParagraphStyle(
        name='BlockQuote',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        spaceAfter=8,
        leftIndent=24,
        rightIndent=12,
        fontName='Times-Italic',
        textColor=HexColor('#333333'),
        borderLeftColor=HexColor('#8B4513'),
        borderLeftWidth=2,
        borderLeftPadding=8,
    ))

    # Table header
    styles.add(ParagraphStyle(
        name='TableHeader',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=11,
        fontName='Helvetica-Bold',
        textColor=HexColor('#ffffff'),
        alignment=TA_CENTER,
    ))

    # Table cell
    styles.add(ParagraphStyle(
        name='TableCell',
        parent=styles['Normal'],
        fontSize=8.5,
        leading=11,
        fontName='Helvetica',
        alignment=TA_CENTER,
    ))

    # Classification label
    styles.add(ParagraphStyle(
        name='ClassLabel',
        parent=styles['Normal'],
        fontSize=10,
        leading=13,
        fontName='Times-Bold',
        textColor=HexColor('#8B4513'),
        spaceAfter=4,
    ))

    return styles


def parse_frontmatter(text):
    """Extract YAML frontmatter and return (metadata_dict, remaining_text)."""
    if text.startswith('---'):
        end = text.find('---', 3)
        if end != -1:
            fm = text[3:end].strip()
            meta = {}
            for line in fm.split('\n'):
                if ':' in line:
                    key, val = line.split(':', 1)
                    meta[key.strip()] = val.strip().strip('"').strip("'")
            return meta, text[end+3:].strip()
    return {}, text


def escape_xml(text):
    """Escape XML special characters for reportlab Paragraphs."""
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    return text


def format_inline(text):
    """Convert markdown inline formatting to reportlab XML tags."""
    # Bold+italic ***text*** or ___text___
    text = re.sub(r'\*\*\*(.*?)\*\*\*', r'<b><i>\1</i></b>', text)
    # Bold **text**
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Italic *text* (but not inside already-processed tags)
    text = re.sub(r'(?<![<])\*([^*]+?)\*', r'<i>\1</i>', text)
    # Italic _text_
    text = re.sub(r'(?<!\w)_([^_]+?)_(?!\w)', r'<i>\1</i>', text)
    # Inline code `text`
    text = re.sub(r'`([^`]+?)`', r'<font face="Courier" size="9">\1</font>', text)
    return text


def parse_table(lines):
    """Parse markdown table lines into a list of rows (list of strings)."""
    rows = []
    for line in lines:
        line = line.strip()
        if line.startswith('|') and line.endswith('|'):
            cells = [c.strip() for c in line[1:-1].split('|')]
            # Skip separator rows (----)
            if all(re.match(r'^[-:]+$', c) for c in cells):
                continue
            rows.append(cells)
    return rows


def build_table(rows, styles):
    """Build a reportlab Table from parsed rows."""
    if not rows:
        return None

    header = rows[0]
    data_rows = rows[1:] if len(rows) > 1 else []

    # Build table data with Paragraphs
    table_data = []
    header_paras = [Paragraph(format_inline(escape_xml(h)), styles['TableHeader']) for h in header]
    table_data.append(header_paras)

    for row in data_rows:
        cell_paras = [Paragraph(format_inline(escape_xml(c)), styles['TableCell']) for c in row]
        table_data.append(cell_paras)

    # Calculate column widths
    num_cols = len(header)
    available = 6.5 * inch
    col_width = available / num_cols
    col_widths = [col_width] * num_cols

    t = Table(table_data, colWidths=col_widths)

    style_commands = [
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a1a2e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, HexColor('#f5f5f0')]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]

    t.setStyle(TableStyle(style_commands))
    return t


def md_to_flowables(md_text, styles):
    """Convert markdown text to a list of reportlab flowables."""
    meta, text = parse_frontmatter(md_text)
    flowables = []

    lines = text.split('\n')
    i = 0
    first_h1 = True

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Skip empty lines
        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if stripped in ('---', '***', '___'):
            flowables.append(Spacer(1, 6))
            flowables.append(HRFlowable(width="100%", thickness=0.5, color=HexColor('#cccccc')))
            flowables.append(Spacer(1, 6))
            i += 1
            continue

        # Headers
        if stripped.startswith('#'):
            match = re.match(r'^(#{1,6})\s+(.*)', stripped)
            if match:
                level = len(match.group(1))
                header_text = match.group(2).strip()
                header_text = escape_xml(header_text)
                header_text = format_inline(header_text)

                if level == 1:
                    if first_h1:
                        flowables.append(Paragraph(header_text, styles['DocTitle']))
                        # Add metadata line if available
                        meta_parts = []
                        if 'playwright' in meta:
                            meta_parts.append(meta['playwright'])
                        if 'date' in meta:
                            meta_parts.append(meta['date'])
                        if 'classification' in meta:
                            meta_parts.append(f"Classification: {meta['classification'].upper()}")
                        if meta_parts:
                            flowables.append(Paragraph(' | '.join(meta_parts), styles['Metadata']))
                        flowables.append(HRFlowable(width="100%", thickness=1.5, color=HexColor('#8B4513')))
                        flowables.append(Spacer(1, 12))
                        first_h1 = False
                    else:
                        flowables.append(Paragraph(header_text, styles['DocTitle']))
                elif level == 2:
                    flowables.append(Paragraph(header_text, styles['Heading2Custom']))
                else:
                    flowables.append(Paragraph(header_text, styles['Heading3Custom']))
                i += 1
                continue

        # Table detection
        if stripped.startswith('|') and '|' in stripped[1:]:
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                table_lines.append(lines[i])
                i += 1
            rows = parse_table(table_lines)
            if rows:
                t = build_table(rows, styles)
                if t:
                    flowables.append(Spacer(1, 4))
                    flowables.append(t)
                    flowables.append(Spacer(1, 8))
            continue

        # Blockquote
        if stripped.startswith('>'):
            quote_lines = []
            while i < len(lines) and (lines[i].strip().startswith('>') or (lines[i].strip() and quote_lines)):
                raw = lines[i].strip()
                if raw.startswith('>'):
                    raw = raw[1:].strip()
                if not raw and not lines[i].strip().startswith('>'):
                    break
                quote_lines.append(raw)
                i += 1
            quote_text = ' '.join(quote_lines)
            quote_text = escape_xml(quote_text)
            quote_text = format_inline(quote_text)
            flowables.append(Spacer(1, 4))
            flowables.append(Paragraph(quote_text, styles['BlockQuote']))
            flowables.append(Spacer(1, 4))
            continue

        # Regular paragraph - collect consecutive non-empty, non-special lines
        para_lines = []
        while i < len(lines):
            cl = lines[i].strip()
            if not cl:
                i += 1
                break
            if cl.startswith('#') or cl.startswith('|') or cl.startswith('>') or cl in ('---', '***', '___'):
                break
            para_lines.append(cl)
            i += 1

        if para_lines:
            para_text = ' '.join(para_lines)
            para_text = escape_xml(para_text)
            para_text = format_inline(para_text)
            flowables.append(Paragraph(para_text, styles['BodyText2']))

    return flowables


def add_page_number(canvas, doc):
    """Add page numbers and a subtle header line."""
    canvas.saveState()
    # Footer
    canvas.setFont('Times-Roman', 8)
    canvas.setFillColor(HexColor('#888888'))
    canvas.drawCentredString(letter[0] / 2, 0.5 * inch, f"- {doc.page} -")
    # Header line
    canvas.setStrokeColor(HexColor('#e0e0e0'))
    canvas.setLineWidth(0.5)
    canvas.line(inch, letter[1] - 0.6 * inch, letter[0] - inch, letter[1] - 0.6 * inch)
    canvas.restoreState()


def convert_md_to_pdf(md_path, pdf_path):
    """Convert a single markdown file to PDF."""
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    styles = create_styles()

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=1 * inch,
        rightMargin=1 * inch,
        topMargin=0.85 * inch,
        bottomMargin=0.75 * inch,
    )

    flowables = md_to_flowables(md_text, styles)

    if not flowables:
        print(f"  Warning: No content found in {md_path}")
        return False

    doc.build(flowables, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return True


def main():
    src_dir = '/sessions/jolly-cool-planck/mnt/Tragedies'
    md_files = sorted(glob.glob(os.path.join(src_dir, '*.md')))

    if not md_files:
        print("No .md files found!")
        return

    print(f"Found {len(md_files)} markdown files to convert:\n")

    success = 0
    for md_path in md_files:
        basename = os.path.basename(md_path)
        pdf_name = os.path.splitext(basename)[0] + '.pdf'
        pdf_path = os.path.join(src_dir, pdf_name)

        print(f"  Converting: {basename} -> {pdf_name}")
        try:
            if convert_md_to_pdf(md_path, pdf_path):
                success += 1
                print(f"    OK ({os.path.getsize(pdf_path):,} bytes)")
            else:
                print(f"    FAILED (no content)")
        except Exception as e:
            print(f"    ERROR: {e}")

    print(f"\nDone: {success}/{len(md_files)} files converted successfully.")


if __name__ == '__main__':
    main()
