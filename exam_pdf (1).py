"""Printable exam PDFs.

Pages are drawn with Pillow + libraqm, which joins Arabic letters and orders
right-to-left text correctly, then placed into a PDF with ReportLab.
"""
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

FONT_DIR = Path(__file__).parent / "fonts"
DPI = 150
WIDTH, HEIGHT = 1240, 1754  # A4 at 150 dpi
MARGIN = 90
BOTTOM = HEIGHT - 120

LABELS = {
    "العربية": {"name": "الاسم الكامل:", "total": "النقطة:", "page": "صفحة",
               "points": "ن", "key": "عناصر الإجابة", "tf": "○ صح     ○ خطأ"},
    "Français": {"name": "Nom et prénom :", "total": "Note :", "page": "Page",
                 "points": "pts", "key": "Corrigé", "tf": "○ Vrai     ○ Faux"},
    "English": {"name": "Full name:", "total": "Score:", "page": "Page",
                "points": "pts", "key": "Answer key", "tf": "○ True     ○ False"},
}


def _font(size, bold=False):
    if not features.check("raqm"):
        raise RuntimeError("دعم العربية غير متوفر: ثبّت libfribidi0 (انظر packages.txt).")
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size, layout_engine=ImageFont.Layout.RAQM)


class _Pages:
    def __init__(self, rtl):
        self.direction = "rtl" if rtl else "ltr"
        self.rtl = rtl
        self.pages = []
        self.new_page()

    def new_page(self):
        self.page = Image.new("L", (WIDTH, HEIGHT), 255)
        self.draw = ImageDraw.Draw(self.page)
        self.pages.append(self.page)
        self.y = MARGIN

    def text(self, text, y, font, indent=0, draw=None):
        x = WIDTH - MARGIN - indent if self.rtl else MARGIN + indent
        (draw or self.draw).text(
            (x, y), text, font=font, fill=0,
            anchor="ra" if self.rtl else "la", direction=self.direction,
        )

    def wrap(self, text, font, indent=0):
        limit = WIDTH - 2 * MARGIN - indent

        def width(value):
            return self.draw.textlength(value, font=font, direction=self.direction)

        lines = []
        for paragraph in str(text).splitlines() or [""]:
            line = ""
            for word in paragraph.split():
                candidate = f"{line} {word}".strip()
                if width(candidate) <= limit:
                    line = candidate
                    continue
                if line:
                    lines.append(line)
                while width(word) > limit:  # a single very long token
                    cut = len(word) - 1
                    while cut > 1 and width(word[:cut]) > limit:
                        cut -= 1
                    lines.append(word[:cut])
                    word = word[cut:]
                line = word
            lines.append(line)
        return lines

    def room(self, height):
        if self.y + height > BOTTOM and self.y > MARGIN:
            self.new_page()

    def paragraph(self, text, font, indent=0, gap=8):
        step = int(font.size * 1.6)
        for line in self.wrap(text, font, indent):
            self.room(step)
            self.text(line, self.y, font, indent)
            self.y += step
        self.y += gap


def _layout(exam, meta, with_answers):
    """Draw the exam once; student names are stamped on copies afterwards."""
    language = meta.get("language", "العربية")
    labels = LABELS.get(language, LABELS["العربية"])
    pages = _Pages(rtl=language == "العربية")
    title, body, bold, small = _font(36, True), _font(26), _font(26, True), _font(22)

    heading = exam["title"] or meta.get("title", "")
    if with_answers:
        heading = f"{labels['key']} — {heading}"
    pages.paragraph(heading, title)
    pages.paragraph(meta.get("context", ""), small)
    name_y = None
    if not with_answers:
        name_y = pages.y
        pages.text(labels["name"], pages.y, bold)
        pages.y += 50
        pages.paragraph(f"{labels['total']} ........ / {meta['max_score']:g}", bold)
    if exam["instructions"]:
        pages.paragraph(exam["instructions"], small)
    pages.draw.line((MARGIN, pages.y, WIDTH - MARGIN, pages.y), fill=0, width=2)
    pages.y += 25

    lined = {"short": 3, "problem": 9}
    for number, question in enumerate(exam["questions"], start=1):
        text = f"{number}. {question['question']} ({question['points']:g} {labels['points']})"
        extra = (len(question["options"]) + lined.get(question["type"], 1)) * 45
        # Keep a question with its answer space when it fits on one page.
        pages.room(min(len(pages.wrap(text, bold)) * 42 + extra, BOTTOM - MARGIN))
        pages.paragraph(text, bold)
        if with_answers:
            pages.paragraph(f"✔ {question['answer']}", body, indent=40)
            if question["rubric"]:
                pages.paragraph(question["rubric"], small, indent=40)
        elif question["type"] == "mcq":
            for option in question["options"]:
                pages.paragraph(f"○ {option}", body, indent=40, gap=0)
        elif question["type"] == "true_false":
            pages.paragraph(labels["tf"], body, indent=40)
        else:
            for _ in range(lined[question["type"]]):
                pages.room(50)
                pages.y += 50
                for x in range(MARGIN, WIDTH - MARGIN, 14):
                    pages.draw.line((x, pages.y, x + 4, pages.y), fill=120, width=2)
        pages.y += 24
    return pages, labels, name_y


def render_exam_pdf(exam, meta, student_names=None, with_answers=False):
    """Return PDF bytes. With student_names, one pre-named copy per student."""
    pages, labels, name_y = _layout(exam, meta, with_answers)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    bold, small = _font(26, True), _font(20)
    scale = A4[0] / WIDTH
    bases = [ImageReader(page) for page in pages.pages]

    def stamp(text, font, y, indent=0, height=50):
        # Only the strip holding the text is drawn, over the shared page image.
        strip = Image.new("L", (WIDTH, height), 255)
        pages.text(text, 4, font, indent, draw=ImageDraw.Draw(strip))
        pdf.drawImage(ImageReader(strip), 0, A4[1] - (y + height) * scale,
                      width=A4[0], height=height * scale)

    for student in (None,) if with_answers or not student_names else student_names:
        for number, base in enumerate(bases, start=1):
            pdf.drawImage(base, 0, 0, width=A4[0], height=A4[1])
            if student and number == 1:
                stamp(f"{labels['name']} {student}", bold, name_y)
            footer = f"{labels['page']} {number}/{len(bases)}"
            if student:
                footer = f"{student} — {footer}"
            stamp(footer, small, HEIGHT - 80)
            pdf.showPage()

    pdf.save()
    return buffer.getvalue()
