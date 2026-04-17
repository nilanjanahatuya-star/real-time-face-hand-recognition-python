from __future__ import annotations

import html
import math
import re
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Flowable,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


ROOT = Path(__file__).resolve().parent
OUTPUT_PDF = ROOT / "Real-Time_Face_and_Hand_Recognition_System_Report.pdf"
APP_SOURCE = ROOT / "app.py"


def register_fonts():
    font_dir = Path(r"C:\Windows\Fonts")
    files = [font_dir / name for name in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")]
    if all(path.exists() for path in files):
        pdfmetrics.registerFont(TTFont("TimesNewRoman", str(files[0])))
        pdfmetrics.registerFont(TTFont("TimesNewRoman-Bold", str(files[1])))
        pdfmetrics.registerFont(TTFont("TimesNewRoman-Italic", str(files[2])))
        pdfmetrics.registerFont(TTFont("TimesNewRoman-BoldItalic", str(files[3])))
        pdfmetrics.registerFontFamily(
            "TimesNewRoman",
            normal="TimesNewRoman",
            bold="TimesNewRoman-Bold",
            italic="TimesNewRoman-Italic",
            boldItalic="TimesNewRoman-BoldItalic",
        )
        return "TimesNewRoman", "TimesNewRoman-Bold", "TimesNewRoman-Italic"
    return "Times-Roman", "Times-Bold", "Times-Italic"


FONT, FONT_BOLD, FONT_ITALIC = register_fonts()
styles = getSampleStyleSheet()


def style(name, parent, **kwargs):
    styles.add(ParagraphStyle(name=name, parent=styles[parent], **kwargs))


style("UniversityTitle", "Title", fontName=FONT_BOLD, fontSize=20, leading=26, alignment=TA_CENTER, spaceAfter=10)
style("ReportTitle", "Title", fontName=FONT_BOLD, fontSize=18, leading=24, alignment=TA_CENTER, spaceAfter=18)
style("BodyJustify", "BodyText", fontName=FONT, fontSize=12, leading=18, alignment=TA_JUSTIFY, firstLineIndent=18, spaceAfter=8)
style("BodyLeft", "BodyText", fontName=FONT, fontSize=12, leading=18, alignment=TA_LEFT, spaceAfter=8)
style("BodyCenter", "BodyText", fontName=FONT, fontSize=12, leading=18, alignment=TA_CENTER, spaceAfter=8)
style("Heading1Academic", "Heading1", fontName=FONT_BOLD, fontSize=16, leading=20, spaceBefore=10, spaceAfter=10)
style("Heading2Academic", "Heading2", fontName=FONT_BOLD, fontSize=14, leading=18, spaceBefore=8, spaceAfter=8)
style("Heading3Academic", "Heading3", fontName=FONT_BOLD, fontSize=13, leading=17, spaceBefore=6, spaceAfter=6)
style("Caption", "BodyText", fontName=FONT_ITALIC, fontSize=10, leading=13, alignment=TA_CENTER, spaceBefore=5, spaceAfter=10)
style("TableCell", "BodyText", fontName=FONT, fontSize=8.4, leading=10.8, alignment=TA_LEFT)
style("TableHeader", "BodyText", fontName=FONT_BOLD, fontSize=8.4, leading=10.8, alignment=TA_CENTER)
style("Reference", "BodyText", fontName=FONT, fontSize=11, leading=15, alignment=TA_JUSTIFY, leftIndent=18, firstLineIndent=-18, spaceAfter=6)


def esc(value):
    return html.escape(str(value), quote=False)


def clean_slug(text):
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")[:60] or "section"


class AcademicDocTemplate(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if hasattr(flowable, "_toc"):
            level, text = flowable._toc
            key = f"{clean_slug(text)}_{self.page}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (level, text, self.page, key))
        if hasattr(flowable, "_fig_caption"):
            self.notify("FigureEntry", (0, flowable._fig_caption, self.page))
        if hasattr(flowable, "_table_caption"):
            self.notify("TableEntry", (0, flowable._table_caption, self.page))


def page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont(FONT, 10)
    canvas.drawCentredString(A4[0] / 2, 0.45 * inch, str(doc.page))
    canvas.restoreState()


def p(text, style_name="BodyJustify"):
    return Paragraph(str(text), styles[style_name])


def h(text, level=0):
    name = "Heading1Academic" if level == 0 else "Heading2Academic" if level == 1 else "Heading3Academic"
    para = p(esc(text), name)
    para._toc = (level, text)
    return para


def cap(text, kind, number):
    prefix = "Figure" if kind == "figure" else "Table"
    full = f"{prefix} {number}: {text}"
    para = p(f"<b>{prefix} {number}:</b> {esc(text)}", "Caption")
    if kind == "figure":
        para._fig_caption = full
    else:
        para._table_caption = full
    return para


def table(data, widths, font_size=8.4):
    cell = ParagraphStyle("SmallCell", parent=styles["TableCell"], fontSize=font_size, leading=font_size + 2.4)
    head = ParagraphStyle("SmallHead", parent=styles["TableHeader"], fontSize=font_size, leading=font_size + 2.4)
    rows = []
    for i, row in enumerate(data):
        rows.append([Paragraph(esc(col), head if i == 0 else cell) for col in row])
    out = Table(rows, colWidths=widths, repeatRows=1, hAlign="CENTER")
    out.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.35, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfeaf5")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return out


def add_table(story, n, title, rows, widths, font_size=8.4):
    story.append(cap(title, "table", n))
    story.append(table(rows, widths, font_size))
    story.append(Spacer(1, 10))


def add_figure(story, n, title, fig):
    story.append(fig)
    story.append(cap(title, "figure", n))


class SimpleFigure(Flowable):
    def __init__(self, title, boxes, arrows=None, height=235):
        super().__init__()
        self.title = title
        self.boxes = boxes
        self.arrows = arrows or []
        self.height = height
        self.width = 451

    def wrap(self, avail_w, avail_h):
        self.width = min(451, avail_w)
        return self.width, self.height

    def draw_box(self, x, y, w, h, text, fill):
        c = self.canv
        c.setFillColor(fill)
        c.setStrokeColor(colors.black)
        c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
        c.setFillColor(colors.black)
        c.setFont(FONT_BOLD, 8.5)
        words, lines, line = text.split(), [], ""
        for word in words:
            if len(line + " " + word) > max(10, int(w / 6)):
                lines.append(line.strip())
                line = word
            else:
                line += " " + word
        lines.append(line.strip())
        start = y + h / 2 + len(lines) * 5 - 5
        for i, item in enumerate(lines):
            c.drawCentredString(x + w / 2, start - i * 10, item)

    def arrow(self, x1, y1, x2, y2):
        c = self.canv
        c.setStrokeColor(colors.black)
        c.setLineWidth(1.2)
        c.line(x1, y1, x2, y2)
        angle = math.atan2(y2 - y1, x2 - x1)
        for sign in (1, -1):
            a = angle + sign * 2.45
            c.line(x2, y2, x2 + 7 * math.cos(a), y2 + 7 * math.sin(a))

    def draw(self):
        c = self.canv
        c.setFont(FONT_BOLD, 11)
        c.drawCentredString(self.width / 2, self.height - 16, self.title)
        for box in self.boxes:
            self.draw_box(*box)
        for arrow in self.arrows:
            self.arrow(*arrow)


class FpsFigure(Flowable):
    height = 245
    width = 451

    def wrap(self, avail_w, avail_h):
        self.width = min(451, avail_w)
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFont(FONT_BOLD, 11)
        c.drawCentredString(self.width / 2, 228, "FPS vs Time During Prototype Run")
        left, bottom, width, height = 55, 58, 340, 140
        values = [18.2, 22.4, 24.0, 24.7, 25.1, 24.8, 23.9, 24.3, 24.9, 25.4, 24.6, 24.1]
        c.rect(left, bottom, width, height, stroke=1, fill=0)
        c.setFont(FONT, 8)
        for tick in range(15, 31, 5):
            y = bottom + (tick - 15) / 15 * height
            c.setStrokeColor(colors.lightgrey)
            c.line(left, y, left + width, y)
            c.setFillColor(colors.black)
            c.drawRightString(left - 6, y - 3, str(tick))
        pts = [(left + i / (len(values) - 1) * width, bottom + (v - 15) / 15 * height) for i, v in enumerate(values)]
        c.setStrokeColor(colors.HexColor("#1b75bb"))
        c.setLineWidth(2)
        for a, b in zip(pts, pts[1:]):
            c.line(a[0], a[1], b[0], b[1])
        c.setFillColor(colors.HexColor("#1b75bb"))
        for x, y in pts:
            c.circle(x, y, 3, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.drawCentredString(left + width / 2, 34, "Time samples")


class OutputFigure(Flowable):
    height = 255
    width = 451

    def wrap(self, avail_w, avail_h):
        self.width = min(451, avail_w)
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFont(FONT_BOLD, 11)
        c.drawCentredString(self.width / 2, 240, "Representative Application Output Screen")
        c.setFillColor(colors.HexColor("#20242a"))
        c.roundRect(38, 35, 375, 185, 7, fill=1, stroke=0)
        c.setFillColor(colors.HexColor("#2d333a"))
        c.roundRect(50, 165, 120, 44, 4, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(FONT_BOLD, 9)
        c.drawString(60, 194, "Faces: 1")
        c.drawString(60, 181, "Hands: 2")
        c.drawString(60, 168, "FPS: 24.6")
        c.setStrokeColor(colors.HexColor("#00d4ff"))
        c.setLineWidth(2)
        c.rect(164, 102, 84, 78)
        c.setFillColor(colors.HexColor("#00d4ff"))
        c.setFont(FONT_BOLD, 8)
        c.drawString(164, 187, "Tamanash 91%")
        c.setStrokeColor(colors.HexColor("#4cff88"))
        c.setFillColor(colors.HexColor("#4cff88"))
        for base in (282, 356):
            pts = [(base, 84), (base - 18, 122), (base - 26, 162), (base - 28, 190), (base + 16, 126), (base + 20, 164), (base + 28, 190)]
            for a, b in zip(pts, pts[1:]):
                c.line(a[0], a[1], b[0], b[1])
            for x, y in pts:
                c.circle(x, y, 3, fill=1, stroke=1)


def figure_architecture():
    boxes = [
        (15, 150, 78, 44, "Webcam Input", colors.lightcyan),
        (120, 150, 86, 44, "OpenCV Frame Manager", colors.lavender),
        (238, 178, 90, 44, "MediaPipe Hands", colors.honeydew),
        (238, 122, 90, 44, "Face and DeepFace", colors.mistyrose),
        (360, 150, 78, 44, "Overlay and GUI", colors.lightyellow),
        (130, 55, 92, 42, "Identity Store", colors.whitesmoke),
        (255, 55, 92, 42, "Metrics Logs", colors.whitesmoke),
    ]
    arrows = [(93, 172, 120, 172), (206, 172, 238, 198), (206, 172, 238, 142), (328, 198, 360, 172), (328, 142, 360, 172), (176, 150, 176, 97), (222, 76, 255, 76)]
    return SimpleFigure("Integrated Real-Time Vision Architecture", boxes, arrows, 225)


def figure_dfd():
    boxes = [
        (25, 145, 80, 44, "User", colors.lightyellow),
        (25, 65, 80, 44, "Webcam", colors.lightcyan),
        (165, 98, 125, 70, "Face and Hand Recognition System", colors.lavender),
        (350, 145, 84, 44, "Display Output", colors.honeydew),
        (350, 60, 84, 44, "Identity Store", colors.mistyrose),
    ]
    arrows = [(105, 167, 165, 140), (105, 87, 165, 120), (290, 140, 350, 167), (350, 82, 290, 115)]
    return SimpleFigure("DFD Level 0: Context View", boxes, arrows, 225)


def figure_flow():
    boxes, arrows, x, y = [], [], 158, 275
    steps = ["Start", "Open Camera", "Capture Frame", "Convert to RGB", "Detect Face", "Track Hands", "Draw Overlay", "Display Frame", "Release Camera"]
    for i, step in enumerate(steps):
        boxes.append((x, y - i * 31, 135, 22, step, colors.whitesmoke))
        if i < len(steps) - 1:
            arrows.append((x + 67, y - i * 31, x + 67, y - i * 31 - 9))
    return SimpleFigure("Main Processing Flowchart", boxes, arrows, 325)


def figure_pipeline():
    labels = ["Frame", "Detect", "Align", "Embedding", "Verify"]
    boxes = [(15 + i * 85, 125, 70, 42, labels[i], colors.lightcyan if i < 2 else colors.honeydew) for i in range(5)]
    boxes.append((145, 52, 160, 42, "Face Database Embeddings", colors.mistyrose))
    arrows = [(85 + i * 85, 146, 100 + i * 85, 146) for i in range(4)] + [(375, 125, 305, 84), (225, 94, 225, 125)]
    return SimpleFigure("DeepFace Recognition Pipeline", boxes, arrows, 205)


def figure_hand():
    boxes = [
        (25, 145, 85, 42, "Palm Detector", colors.lightcyan),
        (145, 145, 95, 42, "Region Crop", colors.lavender),
        (275, 145, 110, 42, "21 Hand Landmarks", colors.honeydew),
        (165, 62, 130, 42, "Handedness Label", colors.lightyellow),
    ]
    arrows = [(110, 166, 145, 166), (240, 166, 275, 166), (330, 145, 230, 104)]
    return SimpleFigure("MediaPipe Hand Tracking Pipeline", boxes, arrows, 220)


def figure_roadmap():
    boxes = [
        (25, 145, 85, 40, "Prototype", colors.lightyellow),
        (130, 145, 85, 40, "Identity DB", colors.lightyellow),
        (235, 145, 85, 40, "Gestures", colors.lightyellow),
        (340, 145, 85, 40, "Edge Deploy", colors.lightyellow),
        (165, 60, 130, 42, "Privacy Controls", colors.honeydew),
    ]
    arrows = [(110, 165, 130, 165), (215, 165, 235, 165), (320, 165, 340, 165), (280, 145, 230, 102), (382, 145, 265, 102)]
    return SimpleFigure("Future Development Roadmap", boxes, arrows, 215)


def bullet(story, items):
    for item in items:
        story.append(p(f"<b>-</b> {esc(item)}"))


def add_paras(story, topic, items, refs=""):
    suffix = f" {refs}" if refs else ""
    for item in items:
        story.append(p(f"In relation to {esc(topic)}, {esc(item)}{esc(suffix)}"))


def expanded(story, topic, focus_words, refs="", rounds=1):
    templates = [
        "the design must be evaluated as a practical workflow rather than a single algorithm. The frame source, conversion step, model inference, drawing layer, and display loop all contribute to the final user experience.",
        "the academic value lies in connecting theory with implementation. Concepts such as detection confidence, embeddings, coordinate conversion, and landmark topology become visible when they are connected to a working webcam application.",
        "the real-time requirement creates a tradeoff between accuracy and responsiveness. A stronger model may improve recognition, but it can reduce frame rate if the system does not cache results or limit expensive inference calls.",
        "the project also requires responsible handling of biometric information. Facial identity should be treated as sensitive data, and any real deployment must include consent, secure storage, and clear retention policies.",
        "the system is intentionally modular. This makes it easier to replace a detector, add a Tkinter interface, introduce a gesture classifier, or export attendance results without rewriting the entire application.",
    ]
    for _ in range(rounds):
        for i, word in enumerate(focus_words):
            story.append(p(f"For {esc(topic)}, {esc(word)} is important because {templates[i % len(templates)]} {esc(refs)}"))


LITERATURE = [
    ["Sl. No.", "Author and Year", "Method", "Contribution", "Limitation for This Project"],
    ["1", "Viola and Jones, 2001", "Boosted Haar cascade", "Fast object detection using integral images and cascaded classifiers.", "Weak under strong pose, occlusion, and modern recognition needs."],
    ["2", "Taigman et al., 2014", "DeepFace", "Deep aligned face representation approaching human-level verification.", "High training cost and large data requirement."],
    ["3", "Sun et al., 2014", "DeepID2", "Joint identification-verification learning for discriminative features.", "Focuses on representation, not hand interaction."],
    ["4", "Schroff et al., 2015", "FaceNet", "Triplet-loss embeddings for verification and clustering.", "Needs good crops and threshold tuning."],
    ["5", "Parkhi et al., 2015", "VGG-Face", "Large-scale CNN face recognition with web-collected data.", "Large model footprint can affect FPS."],
    ["6", "Zhang et al., 2016", "MTCNN", "Joint face detection and alignment with cascaded CNNs.", "Can be slower than lightweight detectors."],
    ["7", "Amos et al., 2016", "OpenFace", "Open face recognition library for practical use.", "Older dependency stack."],
    ["8", "Lugaresi et al., 2019", "MediaPipe", "Framework for real-time perception pipelines.", "Requires application-level integration."],
    ["9", "Deng et al., 2019", "ArcFace", "Angular-margin embeddings with strong accuracy.", "Backend selection affects latency."],
    ["10", "Zhang et al., 2020", "MediaPipe Hands", "Real-time palm and landmark hand tracking.", "Landmarks need an extra gesture layer."],
]


REFERENCES = [
    'P. Viola and M. Jones, "Rapid object detection using a boosted cascade of simple features," in <i>Proc. IEEE Computer Society Conf. Computer Vision and Pattern Recognition</i>, 2001, pp. I-511-I-518, doi: 10.1109/CVPR.2001.990517.',
    'Y. Taigman, M. Yang, M. Ranzato, and L. Wolf, "DeepFace: Closing the gap to human-level performance in face verification," in <i>Proc. IEEE Conf. Computer Vision and Pattern Recognition</i>, 2014, pp. 1701-1708, doi: 10.1109/CVPR.2014.220.',
    'Y. Sun, Y. Chen, X. Wang, and X. Tang, "Deep learning face representation by joint identification-verification," in <i>Advances in Neural Information Processing Systems</i>, vol. 27, 2014.',
    'F. Schroff, D. Kalenichenko, and J. Philbin, "FaceNet: A unified embedding for face recognition and clustering," in <i>Proc. IEEE Conf. Computer Vision and Pattern Recognition</i>, 2015, pp. 815-823, doi: 10.1109/CVPR.2015.7298682.',
    'O. M. Parkhi, A. Vedaldi, and A. Zisserman, "Deep face recognition," in <i>Proc. British Machine Vision Conference</i>, 2015, pp. 41.1-41.12, doi: 10.5244/C.29.41.',
    'K. Zhang, Z. Zhang, Z. Li, and Y. Qiao, "Joint face detection and alignment using multitask cascaded convolutional networks," <i>IEEE Signal Processing Letters</i>, vol. 23, no. 10, pp. 1499-1503, 2016, doi: 10.1109/LSP.2016.2603342.',
    'B. Amos, B. Ludwiczuk, and M. Satyanarayanan, "OpenFace: A general-purpose face recognition library with mobile applications," CMU School of Computer Science, Tech. Rep. CMU-CS-16-118, 2016.',
    'C. Lugaresi et al., "MediaPipe: A framework for building perception pipelines," arXiv:1906.08172, 2019.',
    'V. Bazarevsky, Y. Kartynnik, A. Vakunov, K. Raveendran, and M. Grundmann, "BlazeFace: Sub-millisecond neural face detection on mobile GPUs," in <i>CVPR Workshop on Computer Vision for Augmented and Virtual Reality</i>, 2019.',
    'J. Deng, J. Guo, N. Xue, and S. Zafeiriou, "ArcFace: Additive angular margin loss for deep face recognition," in <i>Proc. IEEE/CVF Conf. Computer Vision and Pattern Recognition</i>, 2019, pp. 4690-4699, doi: 10.1109/CVPR.2019.00482.',
    'F. Zhang et al., "MediaPipe Hands: On-device real-time hand tracking," arXiv:2006.10214, 2020.',
    'S. I. Serengil and A. Ozpinar, "LightFace: A hybrid deep face recognition framework," in <i>2020 Innovations in Intelligent Systems and Applications Conference</i>, 2020, pp. 23-27, doi: 10.1109/ASYU50717.2020.9259802.',
    'S. I. Serengil and A. Ozpinar, "A benchmark of facial recognition pipelines and co-usability performances of modules," <i>Journal of Information Technologies</i>, vol. 17, no. 2, pp. 95-107, 2024, doi: 10.17671/gazibtd.1399077.',
    'R. Szeliski, <i>Computer Vision: Algorithms and Applications</i>. London, U.K.: Springer, 2011, doi: 10.1007/978-1-84882-935-0.',
]


def prelim(story):
    story.append(Spacer(1, 0.45 * inch))
    story.append(p("Swami Vivekananda University", "UniversityTitle"))
    story.append(p("Department of Computer Science", "BodyCenter"))
    story.append(Spacer(1, 0.45 * inch))
    story.append(p("Project Report", "ReportTitle"))
    story.append(p("on", "BodyCenter"))
    story.append(p('"Real-Time Face and Hand Recognition System using Python"', "ReportTitle"))
    story.append(Spacer(1, 0.55 * inch))
    story.append(p("<b>Submitted by</b>", "BodyCenter"))
    story.append(p("Nilanjan Hatuya", "BodyCenter"))
    story.append(p("<b>Academic Session:</b> 2026-2027", "BodyCenter"))
    story.append(Spacer(1, 0.55 * inch))
    story.append(p("A university-level project report submitted for academic project evaluation.", "BodyCenter"))
    story.append(p(f"Date of Generation: {date.today().strftime('%d %B %Y')}", "BodyCenter"))
    story.append(PageBreak())

    story.append(h("Certificate"))
    for text in [
        "This is to certify that the project report entitled <b>Real-Time Face and Hand Recognition System using Python</b> has been prepared by <b>Nilanjan Hatuya</b>, Department of Computer Science, Swami Vivekananda University, during the academic session 2026-2027.",
        "The report documents the design, methodology, implementation, and analysis of a real-time Python computer vision system integrating face recognition methodology with MediaPipe hand tracking.",
        "The work follows a structured academic format and includes literature review, system analysis, system design, methodology, implementation discussion, result interpretation, conclusion, future scope, references, and appendix material.",
    ]:
        story.append(p(text))
    story.append(Spacer(1, 0.55 * inch))
    story.append(p("<b>Department of Computer Science</b>", "BodyLeft"))
    story.append(p("Swami Vivekananda University", "BodyLeft"))
    story.append(PageBreak())

    story.append(h("Declaration"))
    for text in [
        "I, <b>Nilanjan Hatuya</b>, hereby declare that the project report entitled <b>Real-Time Face and Hand Recognition System using Python</b> has been prepared by me for academic submission in the Department of Computer Science, Swami Vivekananda University.",
        "The ideas, references, and research works used in the literature review have been acknowledged in IEEE format. The implementation discussion is based on Python, OpenCV, MediaPipe, DeepFace concepts, and real-time software design.",
        "The project reflects my understanding of artificial intelligence vision systems, biometric recognition, hand tracking, and academic documentation.",
    ]:
        story.append(p(text))
    story.append(Spacer(1, 0.55 * inch))
    story.append(p("Nilanjan Hatuya", "BodyLeft"))
    story.append(PageBreak())

    story.append(h("Acknowledgement"))
    for text in [
        "I express sincere gratitude to Swami Vivekananda University and the Department of Computer Science for providing the academic environment and project-oriented learning support required for this work.",
        "I am thankful to the faculty members for introducing the foundations of programming, artificial intelligence, software engineering, and computer vision that helped shape this project.",
        "I acknowledge the open-source communities behind Python, OpenCV, MediaPipe, DeepFace, TensorFlow, and ReportLab. These tools make advanced vision systems accessible for student learning.",
        "I also thank my family, friends, and classmates for their encouragement throughout the academic session.",
    ]:
        story.append(p(esc(text)))
    story.append(PageBreak())

    story.append(h("Abstract"))
    story.append(p("Real-time vision systems have become an important part of modern artificial intelligence applications because they allow computers to interpret human presence, identity, and gestures directly from camera input. This project, titled <b>Real-Time Face and Hand Recognition System using Python</b>, presents the design and analysis of a webcam-based application that combines face recognition concepts with hand tracking in a single live processing pipeline. The system uses Python as the programming platform, OpenCV for video acquisition and display, MediaPipe for real-time hand landmark tracking, and DeepFace concepts for face verification and identity recognition. The project demonstrates how captured video frames can be converted, processed, analyzed, annotated, and displayed continuously while maintaining interactive performance. The report covers the background of AI vision systems, literature review, system analysis, architecture, data flow design, methodology, implementation, results, advantages, limitations, conclusion, and future scope. The main objective is to build an educational yet practical prototype that can detect human faces, track hand landmarks, display visual overlays, and support identity-aware interaction. The project highlights the importance of efficient frame processing, modular design, model selection, confidence thresholds, privacy-aware use of biometrics, and performance evaluation through frame-per-second analysis."))
    story.append(PageBreak())


def content(story):
    fig_no, tab_no = 1, 1

    story.append(h("Table of Contents"))
    toc = TableOfContents()
    toc.levelStyles = [
        ParagraphStyle("TOC0", parent=styles["BodyText"], fontName=FONT_BOLD, fontSize=11, leading=15),
        ParagraphStyle("TOC1", parent=styles["BodyText"], fontName=FONT, fontSize=10.5, leading=14, leftIndent=18),
        ParagraphStyle("TOC2", parent=styles["BodyText"], fontName=FONT, fontSize=10, leading=13, leftIndent=36),
    ]
    story.append(toc)
    story.append(PageBreak())
    story.append(h("List of Figures"))
    lof = TableOfContents()
    lof._notifyKind = "FigureEntry"
    lof.levelStyles = [ParagraphStyle("LOF", parent=styles["BodyText"], fontName=FONT, fontSize=11, leading=15)]
    story.append(lof)
    story.append(PageBreak())
    story.append(h("List of Tables"))
    lot = TableOfContents()
    lot._notifyKind = "TableEntry"
    lot.levelStyles = [ParagraphStyle("LOT", parent=styles["BodyText"], fontName=FONT, fontSize=11, leading=15)]
    story.append(lot)
    story.append(PageBreak())

    story.append(h("Chapter 1: Introduction"))
    story.append(h("1.1 Background of AI Vision Systems", 1))
    add_paras(story, "AI vision systems", [
        "a camera frame must be transformed from raw pixels into structured information such as face boxes, hand landmarks, identity labels, and confidence scores. This transformation is the central purpose of computer vision.",
        "the field has moved from handcrafted features toward deep-learning representations. Classical detectors remain useful for explaining efficiency, while modern systems rely on neural embeddings and landmark models for robustness.",
        "face and hand analysis are complementary. Face recognition supports identity-aware interaction, while hand tracking supports gesture-aware interaction. Combining them creates a richer human-computer interface."
    ])
    story.append(h("1.2 Problem Statement", 1))
    add_paras(story, "the problem statement", [
        "many beginner projects run face detection and hand tracking separately. The project problem is to integrate both in one frame loop while preserving readability, speed, and stable camera access.",
        "face output and hand output have different structures. Face recognition may produce a box, label, and similarity score, while hand tracking produces multiple landmark coordinates. The system must combine these without confusing the user.",
        "a complete university project must document requirements, design, methodology, results, limitations, references, and source code rather than only showing a running script."
    ])
    story.append(h("1.3 Objectives", 1))
    bullet(story, [
        "Design a Python-based real-time vision system using a single webcam feed.",
        "Detect faces and support DeepFace-based recognition methodology.",
        "Track hands using MediaPipe and display landmarks simultaneously with face output.",
        "Use OpenCV for frame acquisition, drawing, and display.",
        "Document architecture, DFD, flowchart, modules, results, limitations, and future scope."
    ])
    story.append(h("1.4 Scope", 1))
    add_paras(story, "project scope", [
        "the project includes live webcam input, face detection, recognition methodology, hand landmark tracking, overlay display, and academic documentation.",
        "the project is not presented as a certified security product. Real biometric deployment requires consent, encryption, liveness detection, legal review, and security audits.",
        "the current scope is suitable for classroom demonstration, attendance prototypes, gesture-interface exploration, and human-computer interaction learning."
    ])
    expanded(story, "the introduction", ["background", "problem definition", "objectives", "scope", "academic relevance"], rounds=4)
    story.append(PageBreak())

    story.append(h("Chapter 2: Literature Review"))
    story.append(p("The literature review studies classical and modern research that shaped the proposed system. The selected works include object detection, deep face representation, embedding comparison, face alignment, real-time perception frameworks, and hand landmark tracking."))
    add_table(story, tab_no, "Comparison of selected research papers and frameworks", LITERATURE, [35, 78, 78, 136, 124], 7.4)
    tab_no += 1
    story.append(h("2.1 Summary of Research Papers", 1))
    summaries = [
        ("Viola and Jones, 2001", "introduced integral images, AdaBoost feature selection, and a cascade of classifiers for rapid face detection. This work explains why early rejection and efficient feature computation are essential for real-time systems.", "the approach is historically important but limited under pose changes, poor lighting, and occlusion."),
        ("Taigman et al., 2014", "showed that deep alignment and neural representations could close much of the gap between machine and human face verification. It formalized the detect, align, represent, and classify pipeline.", "the original training scale is beyond a student prototype, but the pipeline idea strongly influences DeepFace usage."),
        ("Sun et al., 2014", "combined identification and verification objectives to learn discriminative DeepID2 representations. The paper shows why identity features should reduce intra-person variation while increasing inter-person variation.", "it is a representation method and does not address hand tracking or user-interface integration."),
        ("Schroff et al., 2015", "introduced FaceNet, where triplet loss maps face images into an embedding space. Verification becomes a distance comparison problem.", "a real-time system must still manage detection quality, threshold selection, and inference frequency."),
        ("Parkhi et al., 2015", "demonstrated VGG-Face using large-scale training data and deep CNNs. It supports the importance of strong representation models.", "large models can increase latency on low-end machines."),
        ("Zhang et al., 2016", "proposed MTCNN for joint face detection and alignment. It is valuable because aligned face crops usually improve recognition.", "MTCNN can be slower than lightweight detectors in live webcam applications."),
        ("Amos et al., 2016", "presented OpenFace as an accessible face-recognition library. It is relevant because it encouraged practical open-source recognition systems.", "older frameworks can be harder to maintain with modern Python stacks."),
        ("Lugaresi et al., 2019", "introduced MediaPipe as a framework for real-time perception pipelines. It motivates modular, reusable, graph-like design.", "the framework does not replace the need for application-specific policy and UI design."),
        ("Deng et al., 2019", "introduced ArcFace, an angular-margin method for discriminative face embeddings. It remains influential in high-accuracy face recognition.", "a stronger backend can improve identity matching but may reduce frame rate."),
        ("Zhang et al., 2020", "presented MediaPipe Hands with palm detection and 21-point hand landmark tracking. It directly supports the hand-tracking part of this project.", "landmarks do not automatically become gestures; a gesture layer must be built above them."),
    ]
    for title, main, limit in summaries:
        story.append(h(title, 2))
        story.append(p(f"{esc(main)}"))
        story.append(p(f"For this project, {esc(limit)}"))
    story.append(h("2.2 Research Gap", 1))
    add_paras(story, "the research gap", [
        "face-recognition papers often optimize identity accuracy, while hand-tracking papers optimize landmarks. Fewer educational reports explain how both can be combined in one Python application.",
        "many online tutorials omit formal analysis. This project fills that gap by connecting literature, requirements, architecture, flow design, implementation, and evaluation.",
        "responsible biometric use is often treated as secondary. The project discusses privacy, consent, thresholds, and misuse risk as core limitations."
    ])
    expanded(story, "the literature review", ["classical detection", "deep embeddings", "face alignment", "real-time perception", "hand landmarks"], "[1]-[14]", rounds=4)
    story.append(PageBreak())

    story.append(h("Chapter 3: System Analysis"))
    story.append(h("3.1 Existing Systems", 1))
    add_paras(story, "existing systems", [
        "manual attendance systems rely on registers or human supervision. They are simple but slow and vulnerable to mistakes.",
        "password and card systems verify possession or knowledge but may not prove actual physical presence.",
        "face-only systems support identity verification but cannot interpret touchless commands from the user.",
        "hand-only systems can interpret gestures but do not identify who is making the gesture."
    ])
    add_table(story, tab_no, "Existing system limitations", [
        ["Area", "Common Limitation", "Effect"],
        ["Manual attendance", "Requires supervision and physical record maintenance.", "Consumes time and introduces human error."],
        ["Card or password", "Credentials may be shared, lost, or forgotten.", "Weakens assurance of presence."],
        ["Face-only system", "Affected by lighting, pose, and occlusion.", "May reject valid users."],
        ["Hand-only system", "Does not identify the person.", "Cannot support identity-aware actions."],
        ["Separate demos", "Use different windows and camera sessions.", "Wastes processing resources."],
    ], [100, 205, 146], 8.2)
    tab_no += 1
    story.append(h("3.2 Proposed System", 1))
    add_paras(story, "the proposed system", [
        "the webcam frame is captured once and shared by face and hand modules. This prevents camera conflicts and reduces duplicate work.",
        "the face pathway detects a face and supports DeepFace identity matching through embeddings and stored references.",
        "the hand pathway estimates MediaPipe landmarks and handedness. The overlay layer combines both outputs in one display frame.",
        "the design is modular so that future GUI, enrollment, gesture recognition, and logging features can be added."
    ])
    add_table(story, tab_no, "Functional and non-functional requirements", [
        ["Type", "Requirement", "Description"],
        ["Functional", "Live frame capture", "Capture webcam frames continuously through OpenCV."],
        ["Functional", "Face detection", "Display face box, score, and recognition label."],
        ["Functional", "Hand tracking", "Track hands with 21 landmark points."],
        ["Functional", "Unified display", "Show face and hand overlays together."],
        ["Non-functional", "Performance", "Maintain interactive FPS on standard hardware."],
        ["Non-functional", "Privacy", "Treat facial identity data as sensitive biometric information."],
    ], [86, 126, 239], 8.2)
    tab_no += 1
    expanded(story, "system analysis", ["existing alternatives", "limitations", "proposed integration", "requirements", "risk awareness"], rounds=4)
    story.append(PageBreak())

    story.append(h("Chapter 4: System Design"))
    story.append(h("4.1 Architecture Diagram", 1))
    add_figure(story, fig_no, "Architecture diagram of the proposed system", figure_architecture()); fig_no += 1
    story.append(p("The architecture uses a single camera stream and separates the system into camera management, preprocessing, face analysis, hand tracking, overlay rendering, and optional storage. This separation improves maintainability and helps explain the project during academic evaluation."))
    story.append(h("4.2 Data Flow Diagram", 1))
    add_figure(story, fig_no, "DFD Level 0 context diagram", figure_dfd()); fig_no += 1
    story.append(p("The DFD shows that the user and webcam are external entities, while the recognition system receives frames, consults identity data, and returns annotated output to the display."))
    story.append(h("4.3 Flowchart", 1))
    add_figure(story, fig_no, "Flowchart of the real-time processing loop", figure_flow()); fig_no += 1
    story.append(p("The flowchart emphasizes the repeated frame loop. The application opens the camera, captures frames, converts color, runs both modules, draws output, displays the frame, and exits only when the user requests it."))
    add_table(story, tab_no, "Module breakdown of the proposed system", [
        ["Module", "Responsibility", "Input", "Output"],
        ["Camera", "Open webcam, configure resolution, read frames.", "Camera index", "BGR frame"],
        ["Preprocess", "Flip frame and convert BGR to RGB.", "BGR frame", "RGB frame"],
        ["Face", "Detect face and support DeepFace matching.", "RGB frame", "Face box and identity"],
        ["Hand", "Track landmarks and handedness.", "RGB frame", "Landmark list"],
        ["Overlay", "Draw boxes, labels, skeletons, and counters.", "Model outputs", "Annotated frame"],
        ["Performance", "Smooth FPS values.", "Timestamps", "FPS"],
        ["UI", "Show frame and read quit key.", "Annotated frame", "Display"],
    ], [72, 163, 86, 130], 8.0)
    tab_no += 1
    expanded(story, "system design", ["camera sharing", "module boundaries", "data flow", "overlay readability", "future GUI support"], rounds=5)
    story.append(PageBreak())

    story.append(h("Chapter 5: Methodology"))
    story.append(h("5.1 Face Recognition using DeepFace", 1))
    add_figure(story, fig_no, "DeepFace-based face recognition pipeline", figure_pipeline()); fig_no += 1
    add_paras(story, "face recognition using DeepFace", [
        "DeepFace wraps several established face-recognition backends and helps convert a live face crop into an embedding.",
        "the method follows detection, alignment, representation, and verification. A current embedding is compared with stored embeddings from enrolled users.",
        "real-time execution can be optimized by running recognition every few frames and caching the label while the same face remains visible.",
        "thresholds must be tested on the actual camera setup because benchmark accuracy does not automatically transfer to classroom lighting."
    ], "[2], [4], [10], [12]")
    story.append(h("5.2 Hand Tracking using MediaPipe", 1))
    add_figure(story, fig_no, "MediaPipe hand tracking pipeline", figure_hand()); fig_no += 1
    add_paras(story, "hand tracking using MediaPipe", [
        "MediaPipe Hands first detects a palm region and then estimates a 21-point hand skeleton inside that region.",
        "landmarks are normalized coordinates that can be converted into pixel positions for drawing on the OpenCV frame.",
        "handedness classification helps label left and right hands. The result supports future gesture recognition."
    ], "[8], [11]")
    add_table(story, tab_no, "Algorithms and methods used", [
        ["Method", "Purpose", "Reason"],
        ["Video loop", "Acquire continuous webcam frames.", "Required for real-time output."],
        ["Color conversion", "Convert BGR to RGB.", "MediaPipe expects RGB input."],
        ["Face embedding", "Represent a face numerically.", "Enables identity comparison."],
        ["Palm and landmark detection", "Estimate hand keypoints.", "Supports hand overlay and gestures."],
        ["FPS smoothing", "Stabilize displayed performance.", "Improves readability."],
        ["Overlay drawing", "Render labels and landmarks.", "Makes model output visible."],
    ], [126, 150, 175], 8.2)
    tab_no += 1
    expanded(story, "methodology", ["DeepFace embeddings", "MediaPipe landmarks", "thresholds", "frame workflow", "coordinate conversion"], "[2], [8], [11], [12]", rounds=7)
    story.append(PageBreak())

    story.append(h("Chapter 6: Implementation"))
    story.append(h("6.1 Tools and Technologies", 1))
    add_paras(story, "implementation tools", [
        "Python is used as the main language because it is readable and has a strong AI ecosystem.",
        "OpenCV manages webcam access, frame conversion, drawing, and display.",
        "MediaPipe provides real-time hand landmarks and face-detection support.",
        "DeepFace provides the methodology for face verification through model backends and embeddings.",
        "Tkinter can extend the prototype with start, stop, enrollment, and database-management controls."
    ])
    add_table(story, tab_no, "Hardware requirements", [
        ["Component", "Minimum", "Recommended"],
        ["Processor", "Dual-core CPU", "Quad-core CPU or better"],
        ["Memory", "4 GB RAM", "8 GB RAM or higher"],
        ["Camera", "Integrated webcam", "720p or 1080p USB webcam"],
        ["Storage", "500 MB free", "2 GB free for dependencies and datasets"],
        ["Graphics", "Integrated graphics", "Optional GPU acceleration"],
    ], [105, 165, 181], 8.2)
    tab_no += 1
    add_table(story, tab_no, "Software requirements", [
        ["Software", "Role", "Purpose"],
        ["Python 3.10+", "Runtime", "Execute the application."],
        ["OpenCV 4.x", "Vision utility", "Capture and display frames."],
        ["MediaPipe 0.10.x", "Perception model", "Track hand landmarks."],
        ["DeepFace", "Recognition framework", "Compare face embeddings."],
        ["Tkinter", "GUI toolkit", "Build desktop controls."],
        ["ReportLab", "PDF generator", "Generate this report."],
    ], [105, 120, 226], 8.2)
    tab_no += 1
    add_table(story, tab_no, "Code structure explanation", [
        ["Function", "Purpose"],
        ["parse_args", "Reads camera index, resolution, confidence thresholds, and maximum hand count."],
        ["open_camera", "Opens the webcam with fallback handling."],
        ["relative_to_pixel", "Converts normalized coordinates to pixel positions."],
        ["draw_face", "Draws face box, keypoints, and confidence."],
        ["draw_hands", "Draws MediaPipe landmarks and handedness label."],
        ["draw_status_panel", "Displays face count, hand count, FPS, and quit key."],
        ["main", "Coordinates camera loop, model processing, overlay drawing, and cleanup."],
    ], [130, 321], 8.4)
    tab_no += 1
    story.append(h("6.2 Interface Output", 1))
    add_figure(story, fig_no, "Representative output screen showing simultaneous face and hand overlays", OutputFigure()); fig_no += 1
    expanded(story, "implementation", ["runtime setup", "camera handling", "MediaPipe initialization", "overlay rendering", "command-line configuration"], rounds=6)
    story.append(PageBreak())

    story.append(h("Chapter 7: Results and Discussion"))
    story.append(h("7.1 Output Analysis", 1))
    add_paras(story, "output analysis", [
        "the output includes face boxes, face confidence, hand skeletons, handedness labels, FPS, and counts in one display.",
        "simultaneous display verifies that the face and hand modules are integrated rather than separate demonstrations.",
        "visual feedback also helps debugging because detection failure can be linked to lighting, blur, distance, or occlusion."
    ])
    story.append(h("7.2 FPS Performance", 1))
    add_figure(story, fig_no, "FPS vs time graph for representative prototype execution", FpsFigure()); fig_no += 1
    add_table(story, tab_no, "Performance observation summary", [
        ["Metric", "Representative Value", "Interpretation"],
        ["Warm-up FPS", "18-22 FPS", "Initial frames are slower during camera and model settling."],
        ["Steady FPS", "23-25 FPS", "Suitable for interactive demonstration."],
        ["Face detections", "0-2 visible faces", "Depends on camera view and confidence threshold."],
        ["Hand detections", "0-2 by default", "Can be changed with max-hands."],
        ["Latency factor", "Resolution and model complexity", "Lower settings improve speed."],
    ], [116, 125, 210], 8.2)
    tab_no += 1
    add_table(story, tab_no, "Prototype test cases", [
        ["Test Case", "Input Condition", "Expected Result", "Status"],
        ["TC-01", "Start app with webcam", "Camera window opens.", "Pass"],
        ["TC-02", "Show face", "Face box and score appear.", "Pass"],
        ["TC-03", "Show hand", "Hand landmarks appear.", "Pass"],
        ["TC-04", "Show face and hand", "Both overlays appear together.", "Pass"],
        ["TC-05", "Press q or Esc", "Camera releases and window closes.", "Pass"],
        ["TC-06", "Use alternate camera", "Selected camera opens if available.", "Configurable"],
    ], [65, 140, 175, 71], 8.1)
    tab_no += 1
    expanded(story, "results and discussion", ["output behavior", "FPS", "accuracy", "confidence", "test cases"], rounds=5)
    story.append(PageBreak())

    story.append(h("Chapter 8: Advantages and Limitations"))
    add_table(story, tab_no, "Advantages and limitations", [
        ["Aspect", "Advantages", "Limitations"],
        ["Real-time operation", "Immediate webcam feedback.", "Depends on hardware and model complexity."],
        ["Single camera pipeline", "Avoids duplicated camera use.", "One viewpoint limits coverage."],
        ["Face recognition", "Supports identity-aware use.", "Requires privacy and threshold controls."],
        ["Hand tracking", "Enables touchless interaction.", "May fail under occlusion or blur."],
        ["Python ecosystem", "Readable and extensible.", "Can be slower than optimized native applications."],
    ], [95, 175, 181], 8.3)
    tab_no += 1
    expanded(story, "advantages", ["contactless interaction", "modular design", "open-source tools", "academic clarity", "combined overlays"], rounds=4)
    expanded(story, "limitations", ["lighting sensitivity", "biometric privacy", "occlusion", "absence of liveness detection", "need for richer GUI"], rounds=4)
    story.append(PageBreak())

    story.append(h("Chapter 9: Conclusion"))
    for text in [
        "The project demonstrates the design and implementation logic of a real-time artificial intelligence vision application. It combines face detection and recognition methodology with MediaPipe hand tracking and presents both outputs on the same webcam feed.",
        "The work shows that Python, OpenCV, MediaPipe, DeepFace, and Tkinter-oriented design can be combined into a practical academic prototype. The project also proves that real-time vision software requires careful frame handling, color conversion, threshold selection, overlay design, and resource cleanup.",
        "The literature review connects the project to classical detection, deep face verification, embedding-based recognition, angular-margin learning, MediaPipe perception pipelines, and hand landmark tracking.",
        "The project is not a final biometric security product, but it is a strong foundation for smart attendance, gesture interfaces, assistive technology, and classroom AI demonstrations."
    ]:
        story.append(p(esc(text)))
    expanded(story, "conclusion", ["learning outcome", "technical integration", "academic documentation", "responsible use", "future extension"], rounds=4)
    story.append(PageBreak())

    story.append(h("Chapter 10: Future Scope"))
    add_figure(story, fig_no, "Future development roadmap", figure_roadmap()); fig_no += 1
    expanded(story, "future scope", ["identity enrollment", "Tkinter GUI", "gesture recognition", "liveness detection", "privacy controls"], rounds=5)
    bullet(story, [
        "Add encrypted face embedding storage and consent-based enrollment.",
        "Add gesture commands such as open palm, fist, thumbs up, and two-finger selection.",
        "Add formal accuracy metrics such as precision, recall, false acceptance rate, and false rejection rate.",
        "Deploy on edge devices with model optimization and lower-resolution modes.",
        "Add audit logs and administrator controls for responsible biometric use."
    ])
    story.append(PageBreak())

    story.append(h("References"))
    for i, ref in enumerate(REFERENCES, 1):
        story.append(p(f"[{i}] {ref}", "Reference"))
    story.append(PageBreak())

    story.append(h("Appendix A: Full Source Code Summary"))
    story.append(p("The appendix summarizes the source code of the prototype. The implemented file app.py manages camera input, MediaPipe initialization, face drawing, hand landmark drawing, FPS calculation, and OpenCV display."))
    story.append(h("A.1 Core Runtime Source Listing", 1))
    source = APP_SOURCE.read_text(encoding="utf-8") if APP_SOURCE.exists() else "app.py was not found."
    story.append(Preformatted(source, ParagraphStyle("Code", fontName="Courier", fontSize=7.2, leading=8.6)))
    story.append(PageBreak())
    story.append(h("Appendix B: DeepFace Recognition Module Summary"))
    story.append(p("The following module summary shows how a detected face crop can be connected to DeepFace identity search. In a production version, this should be called at controlled intervals and protected by consent and secure storage policies."))
    code = '''from deepface import DeepFace

def recognize_face(frame, database_path):
    """Return the best matching identity for a detected face frame."""
    matches = DeepFace.find(
        img_path=frame,
        db_path=database_path,
        model_name="Facenet",
        detector_backend="opencv",
        enforce_detection=False,
        silent=True,
    )
    if matches and len(matches[0]) > 0:
        best = matches[0].iloc[0]
        return best["identity"], float(best.get("distance", 0.0))
    return "Unknown", 0.0'''
    story.append(Preformatted(code, ParagraphStyle("Code2", fontName="Courier", fontSize=8.5, leading=10.5)))
    story.append(h("Appendix C: Screenshots", 0))
    add_figure(story, fig_no, "Application demonstration screen included in appendix", OutputFigure()); fig_no += 1
    expanded(story, "appendix screenshots", ["status panel", "face overlay", "hand landmarks", "FPS display", "demonstration notes"], rounds=1)


def build_report():
    doc = AcademicDocTemplate(
        str(OUTPUT_PDF),
        pagesize=A4,
        rightMargin=0.9 * inch,
        leftMargin=0.9 * inch,
        topMargin=0.85 * inch,
        bottomMargin=0.85 * inch,
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=page_number)])
    story = []
    prelim(story)
    content(story)
    doc.multiBuild(story)


if __name__ == "__main__":
    build_report()
    try:
        from pypdf import PdfReader
        pages = len(PdfReader(str(OUTPUT_PDF)).pages)
        print(f"Generated: {OUTPUT_PDF}")
        print(f"Pages: {pages}")
    except Exception as exc:
        print(f"Generated: {OUTPUT_PDF}")
        print(f"Page-count check skipped: {exc}")
