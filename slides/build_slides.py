"""Build slides/BurnSmart_Presentation.pptx from reports/slides_outline.md.

Run from the project root:  .venv/bin/python slides/build_slides.py
All slide text, figures and notes come from the outline; the slide-5 table comes from reports/results.csv.
"""
import re
import sys
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import FIGURES_DIR, REPORTS_DIR, ROOT  # noqa: E402

OUTLINE = REPORTS_DIR / "slides_outline.md"
OUT = ROOT / "slides" / "BurnSmart_Presentation.pptx"

NAVY, ORANGE = RGBColor(0x1F, 0x2A, 0x44), RGBColor(0xF0, 0x8A, 0x24)
TEXT, GREY = RGBColor(0x33, 0x33, 0x33), RGBColor(0x88, 0x88, 0x88)
HIGHLIGHT, WHITE = RGBColor(0xFD, 0xE8, 0xD3), RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"
W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.6)
TITLE_PT, BULLET_PT, TABLE_PT = 32, 20, 14


# ---------- outline parsing ----------
def parse_outline(text):
    slides = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, *lines = block.strip().splitlines()
        title = re.sub(r"^Slide \d+:\s*", "", head).strip()
        bullets = [l[2:].strip() for l in lines if l.startswith("- ")]
        fig = re.search(r"\*\*Figure:\*\*\s*`reports/figures/([^`]+)`", block)
        notes = re.search(r"\*\*Speaker notes \((\w+)\):\*\*\s*(.+)", block)
        slides.append({
            "title": title,
            "bullets": bullets,
            "figure": fig.group(1) if fig else None,
            "notes": f"{notes.group(1)}: {strip_md(notes.group(2))}" if notes else "",
        })
    return slides


def strip_md(s):
    return re.sub(r"[`*]", "", s)


def md_runs(s):
    """Split '**bold** text `code` *it*' into [(text, bold)] runs; backticks/italics are dropped."""
    out = []
    s = re.sub(r"\b(MAE|R²|RMSE) (?=[\d~])", "\\1\u00a0", s)  # never wrap a metric away from its number
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", s)):
        if part:
            out.append((re.sub(r"`|(?<!\w)\*|\*(?!\w)", "", part), i % 2 == 1))
    return out


# ---------- drawing helpers ----------
def style(run, size, color=TEXT, bold=False):
    run.font.name, run.font.size, run.font.bold = FONT, Pt(size), bold
    run.font.color.rgb = color


def add_text(slide, x, y, w, h, paragraphs, size=BULLET_PT, bullets=True, color=TEXT, anchor=MSO_ANCHOR.TOP):
    tf = slide.shapes.add_textbox(x, y, w, h).text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        if bullets:
            set_bullet(p)
        for text, bold in md_runs(para):
            r = p.add_run(); r.text = text
            style(r, size, color, bold)
    return tf


def set_bullet(p, indent=Inches(0.32)):
    """Real bullet with a hanging indent, so wrapped lines align with the text, not the dot."""
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(indent)))
    pPr.set("indent", str(-int(indent)))
    for tag, attrs in [("a:buClr", None), ("a:buFont", {"typeface": FONT}), ("a:buChar", {"char": "•"})]:
        el = pPr.makeelement(qn(tag), attrs or {})
        if tag == "a:buClr":
            clr = el.makeelement(qn("a:srgbClr"), {"val": "F08A24"})
            el.append(clr)
        pPr.append(el)


def add_slide_number(slide, number):
    tf = slide.shapes.add_textbox(W - Inches(1.1), H - Inches(0.5), Inches(0.6), Inches(0.3)).text_frame
    tf.paragraphs[0].alignment = PP_ALIGN.RIGHT
    r = tf.paragraphs[0].add_run(); r.text = str(number)
    style(r, 11, GREY)


def add_chrome(slide, title, number):
    """Title, orange accent bar, slide number: identical position on every slide."""
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN, Inches(0.45), Inches(0.12), Inches(0.75))
    bar.fill.solid(); bar.fill.fore_color.rgb = ORANGE; bar.line.fill.background()
    tf = slide.shapes.add_textbox(MARGIN + Inches(0.3), Inches(0.4), W - 2 * MARGIN - Inches(0.3),
                                  Inches(0.85)).text_frame
    tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
    r = tf.paragraphs[0].add_run(); r.text = title
    style(r, TITLE_PT, NAVY, bold=True)
    add_slide_number(slide, number)


def add_figure(slide, name, x, y, max_w, max_h, top=False):
    """Fit inside (max_w, max_h), keep aspect ratio, centre horizontally (and vertically unless top=True)."""
    path = FIGURES_DIR / name
    iw, ih = Image.open(path).size
    scale = min(max_w / iw, max_h / ih)
    w, h = int(iw * scale), int(ih * scale)
    dy = 0 if top else (max_h - h) // 2
    slide.shapes.add_picture(str(path), Emu(x + (max_w - w) // 2), Emu(y + dy), Emu(w), Emu(h))


def add_results_table(slide, x, y, w):
    df = pd.read_csv(REPORTS_DIR / "results.csv")
    cols = ["Model", "MAE", "R²", "MAE lab", "MAE gym"]
    rows, row_h = len(df) + 1, Inches(0.42)
    table = slide.shapes.add_table(rows, len(cols), x, y, w, row_h * rows).table
    widths = [0.34, 0.15, 0.17, 0.17, 0.17]
    for j, frac in enumerate(widths):
        table.columns[j].width = int(w * frac)
    for j, c in enumerate(cols):
        cell = table.cell(0, j)
        cell.fill.solid(); cell.fill.fore_color.rgb = NAVY
        set_cell(cell, c, WHITE, bold=True, right=j > 0)
    for i, r in enumerate(df.itertuples(index=False), start=1):
        rec = dict(zip(df.columns, r))
        best = rec["Model"] == "XGBoost"
        vals = [rec["Model"], f"{rec['MAE']:.2f}", f"{rec['R²']:.4f}", f"{rec['MAE lab']:.2f}", f"{rec['MAE gym']:.2f}"]
        for j, v in enumerate(vals):
            cell = table.cell(i, j)
            cell.fill.solid(); cell.fill.fore_color.rgb = HIGHLIGHT if best else WHITE
            set_cell(cell, v, NAVY if best else TEXT, bold=best, right=j > 0)


def set_cell(cell, text, color, bold=False, right=False):
    cell.margin_left = cell.margin_right = Inches(0.08)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = cell.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT
    r = p.add_run(); r.text = text
    style(r, TABLE_PT, color, bold)


def add_pipeline_diagram(slide, y):
    """Slide 4's optional diagram from the outline: inputs -> ColumnTransformer -> model."""
    labels = ["Inputs", "ColumnTransformer\n(one-hot + scaling)", "Model"]
    box_w, box_h, gap = Inches(3.0), Inches(1.0), Inches(0.9)
    x = (W - (3 * box_w + 2 * gap)) // 2
    for i, label in enumerate(labels):
        bx = x + i * (box_w + gap)
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, y, box_w, box_h)
        box.fill.solid(); box.fill.fore_color.rgb = WHITE
        box.line.color.rgb = NAVY; box.line.width = Pt(1.5)
        tf = box.text_frame
        tf.word_wrap, tf.vertical_anchor = True, MSO_ANCHOR.MIDDLE
        for k, line in enumerate(label.split("\n")):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = line
            style(r, 18 if k == 0 else 14, NAVY, bold=k == 0)
        if i < 2:
            arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, bx + box_w + Inches(0.2), y + box_h // 2 - Inches(0.2),
                                           gap - Inches(0.4), Inches(0.4))
            arrow.fill.solid(); arrow.fill.fore_color.rgb = ORANGE; arrow.line.fill.background()


# ---------- slide builders ----------
CONTENT_Y = Inches(1.6)
CONTENT_H = H - CONTENT_Y - Inches(0.7)
FULL_W = W - 2 * MARGIN


def build_title(prs, s):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, MARGIN + Inches(0.05), Inches(2.3), Inches(1.6), Inches(0.1))
    bar.fill.solid(); bar.fill.fore_color.rgb = ORANGE; bar.line.fill.background()
    tf = slide.shapes.add_textbox(MARGIN, Inches(2.5), FULL_W, Inches(1.4)).text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)  # same inset as the body text, so everything lines up with the bar
    r = tf.paragraphs[0].add_run(); r.text = s["title"]
    style(r, 36, NAVY, bold=True)
    team, course, pitch = s["bullets"]
    add_text(slide, MARGIN, Inches(4.0), FULL_W, Inches(1.0), [team.replace(" · ", "   ·   "), course],
             size=20, bullets=False)
    add_text(slide, MARGIN, Inches(5.3), FULL_W, Inches(0.6), [pitch.replace("Pitch: ", "")],
             size=20, bullets=False, color=ORANGE)
    add_slide_number(slide, 1)
    return slide


def build_content(prs, s, number):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_chrome(slide, s["title"], number)
    fig = s["figure"]
    if number == 5:  # bullets + table on top, wide chart below
        add_text(slide, MARGIN, CONTENT_Y, Inches(5.6), Inches(2.6), s["bullets"], size=18)
        add_results_table(slide, Inches(6.5), CONTENT_Y + Inches(0.1), W - Inches(6.5) - MARGIN)
        add_figure(slide, fig, MARGIN, Inches(4.15), FULL_W, Inches(2.9))
    elif fig and Image.open(FIGURES_DIR / fig).size[0] / Image.open(FIGURES_DIR / fig).size[1] > 2:
        add_text(slide, MARGIN, CONTENT_Y, FULL_W, Inches(2.1), s["bullets"])  # wide chart: text above
        add_figure(slide, fig, MARGIN, Inches(3.75), FULL_W, Inches(3.3))
    elif fig:  # square-ish chart: text left, figure right, both top-aligned
        add_text(slide, MARGIN, CONTENT_Y, Inches(6.9), CONTENT_H, s["bullets"])
        add_figure(slide, fig, Inches(7.8), CONTENT_Y, W - Inches(7.8) - MARGIN, CONTENT_H, top=True)
    else:
        add_text(slide, MARGIN, CONTENT_Y, FULL_W, Inches(3.2), s["bullets"])
        if number == 4:
            add_pipeline_diagram(slide, Inches(5.1))
    return slide


def main():
    slides = parse_outline(OUTLINE.read_text())
    assert len(slides) == 7, f"expected 7 slides in outline, got {len(slides)}"
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    # python-pptx's template carries its own author metadata; replace it with ours
    authors = "M.Faiq Abdullah, M.Haad Rehman"
    cp = prs.core_properties
    cp.author, cp.last_modified_by, cp.title = authors, authors, "BurnSmart: Predicting Calories Burned During Exercise"
    for n, s in enumerate(slides, start=1):
        assert len(s["bullets"]) <= 4, f"slide {n} has more than 4 bullets"
        slide = build_title(prs, s) if n == 1 else build_content(prs, s, n)
        slide.notes_slide.notes_text_frame.text = s["notes"]
    OUT.parent.mkdir(exist_ok=True)
    prs.save(OUT)
    print(f"saved {OUT} ({len(slides)} slides)")


if __name__ == "__main__":
    main()
