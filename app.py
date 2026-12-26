"""AwiiDev · Scans en texte (OCR) — courriers, factures et pages scannées en texte modifiable.

Basé sur RapidOCR (Apache 2.0) et les modèles PP-OCR de PaddleOCR (Apache 2.0).
Arabe : les lettres viennent du modèle arabe ; les chiffres, que ce modèle lit mal,
sont relus par le modèle multilingue dans les blancs qu'il laisse, puis remis à leur place.
Tout se passe sur la machine : les fichiers ne sont envoyés à aucun service.

Variables d'environnement :
  AWIIDEV_EDITION   "complete" = sans la limite de la démo (5 pages par lecture)
  AWIIDEV_THREADS   nombre de cœurs du processeur à utiliser (défaut : tous)
"""
from __future__ import annotations

import base64
import html
import io
import os
import re
import sys
import tempfile
import time
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / "kit"):
    if (p / "awiidev_kit.py").exists():
        sys.path.insert(0, str(p))
        break

import cv2  # noqa: E402
import gradio as gr  # noqa: E402
import numpy as np  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
from bidi.algorithm import get_display  # noqa: E402
from docx import Document  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from PIL import Image, ImageOps, ImageSequence  # noqa: E402
from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR  # noqa: E402
import rapidocr.ch_ppocr_rec.main as _rec  # noqa: E402

import awiidev_kit as kit  # noqa: E402

# Le texte arabe est gardé dans l'ordre visuel brut : les chiffres y sont insérés,
# puis l'ordre de lecture est rétabli une seule fois (voir arabic_line).
_rec.reorder_bidi_for_display = lambda texts: tuple(texts)

FULL = os.environ.get("AWIIDEV_EDITION", "").lower() == "complete"
DEMO_PAGES = 5
MAX_PAGES = 300
THREADS = int(os.environ.get("AWIIDEV_THREADS") or os.cpu_count() or 4)
PDF_DPI = 250
LOW = 0.80                      # en dessous : ligne surlignée « à vérifier »

MODES = {
    "Français, anglais…": "latin",
    "Arabe": "arabic",
    "Arabe + français": "mix",
}
NUM = re.compile(r"^[\d\s.,/:%\-–—]*\d[\d\s.,/:%\-–—]*$")
CODE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.,/:%\-–—°]*$")          # « A4 », « TVA », « N°12 »
PAGE_MARK = re.compile(r"^— Page (\d+) —$")


# ---------------------------------------------------------------- moteurs

BASE = {"Global.log_level": "warning", "Global.use_cls": False,
        "EngineConfig.onnxruntime.intra_op_num_threads": THREADS}


@lru_cache(maxsize=1)
def latin() -> RapidOCR:
    return RapidOCR(params={**BASE, "Global.text_score": 0.5})


@lru_cache(maxsize=1)
def arabic() -> RapidOCR:
    return RapidOCR(params={**BASE, "Global.text_score": 0.0, "Rec.lang_type": LangRec.ARABIC,
                            "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE})


@dataclass
class Line:
    box: list
    text: str
    score: float
    rtl: bool

    @property
    def x0(self): return min(p[0] for p in self.box)
    @property
    def x1(self): return max(p[0] for p in self.box)
    @property
    def y0(self): return min(p[1] for p in self.box)
    @property
    def y1(self): return max(p[1] for p in self.box)
    @property
    def h(self): return self.y1 - self.y0


def crop(img, x0, x1, y0, y1):
    h, w = img.shape[:2]
    return img[max(0, int(y0)):min(h, int(y1)), max(0, int(x0)):min(w, int(x1))]


def quad(img, box):
    """Ligne redressée selon son vrai contour (les scans sont souvent un peu penchés)."""
    pts = np.array(box, dtype=np.float32)
    w = int(max(np.linalg.norm(pts[0] - pts[1]), np.linalg.norm(pts[2] - pts[3])))
    h = int(max(np.linalg.norm(pts[0] - pts[3]), np.linalg.norm(pts[1] - pts[2])))
    if w < 4 or h < 4:
        return np.zeros((0, 0, 3), np.uint8)
    m = cv2.getPerspectiveTransform(pts, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(img, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def read_latin(part) -> tuple[str, float]:
    if part.size == 0 or min(part.shape[:2]) < 6:
        return "", 0.0
    r = latin()(part, use_det=False, use_cls=False, use_rec=True, return_word_box=False, return_single_char_box=False)
    txts, scores = list(r.txts or []), list(r.scores or [])
    return (txts[0].strip(), float(scores[0])) if txts else ("", 0.0)


def arabic_share(s: str) -> float:
    letters = [c for c in s if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if "ARABIC" in unicodedata.name(c, "")) / len(letters)


def arabic_line(img, box, raw: str, chars):
    """Texte arabe d'une ligne, avec les chiffres relus dans les blancs laissés par le modèle arabe."""
    ys = [p[1] for p in box]
    xs = [p[0] for p in box]
    y0, y1, lx0, lx1 = min(ys), max(ys), min(xs), max(xs)
    h = y1 - y0
    spans = [(min(p[0] for p in b), max(p[0] for p in b)) for _, _, b in (chars or [])]
    edges = [lx0] + [v for s in spans for v in s] + [lx1]
    found, cells = {}, []
    box = [list(p) for p in box]
    last = len(spans)
    for k in range(last + 1):
        g0, g1 = edges[2 * k], edges[2 * k + 1]
        if g1 - g0 > 0.5 * h:
            part = crop(img, g0 - 3, g1 + 3, y0, y1)
            t, sc = read_latin(part)
            if not (t and ((sc >= 0.8 and NUM.match(t)) or (sc >= 0.85 and CODE.match(t)))):
                continue
            # Aux deux bouts de la ligne, un trait de tableau ou un grand blanc entre le nombre et le texte
            # = autre colonne : le nombre devient une cellule à part, avec son propre cadre.
            ink, rules = ink_span(part)
            if ink and last and k in (0, last):
                ix0, ix1 = g0 - 3 + ink[0], g0 - 3 + ink[1]
                far = (g1 - ix1) if k == 0 else (ix0 - g0)
                ruled = any((r > ink[1]) if k == 0 else (r < ink[0]) for r in rules)
                if far > 1.5 * h or ruled:
                    cells.append(Line([[ix0, y0], [ix1, y0], [ix1, y1], [ix0, y1]], t, sc, False))
                    for p in box:                        # la ligne arabe s'arrête à sa dernière lettre
                        if k == 0 and p[0] < spans[0][0]:
                            p[0] = spans[0][0]
                        if k == last and p[0] > spans[-1][1]:
                            p[0] = spans[-1][1]
                    continue
            found[k] = t
    out, k = [], 0
    for ch in raw:
        if ch != " ":
            if k in found:
                out.append(f" {found[k]} ")
            k += 1
        out.append(ch)
    if k in found:
        out.append(f" {found[k]} ")
    s = get_display("".join(out), base_dir="R")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([،.:؛!?])", r"\1", s)
    return s, box, cells


def ink_span(part):
    """Colonnes encrées d'un morceau de ligne (hors traits verticaux) et position des traits de tableau."""
    if part.size == 0:
        return None, []
    g = cv2.cvtColor(part, cv2.COLOR_BGR2GRAY) if part.ndim == 3 else part
    dark = (g < 128).sum(axis=0)
    rules = [int(i) for i in np.where(dark >= 0.8 * g.shape[0])[0]]
    cols = [int(i) for i in np.where(dark >= 2)[0] if dark[i] < 0.8 * g.shape[0]]
    return ((cols[0], cols[-1]) if cols else None), rules


def read_page(img, mode: str) -> list[Line]:
    if mode == "latin":
        # Options toujours explicites : RapidOCR garde celles de l'appel précédent.
        r = latin()(img, use_det=True, use_cls=False, use_rec=True, return_word_box=False, return_single_char_box=False)
        return [Line(b.tolist() if hasattr(b, "tolist") else b, t.strip(), float(s), False)
                for b, t, s in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or []) if t.strip()]

    r = arabic()(img, use_det=True, use_cls=False, use_rec=True, return_word_box=True, return_single_char_box=True)
    lines = []
    if r.boxes is None:
        return lines
    for box, raw, sc, chars in zip(r.boxes, r.txts, r.scores, r.word_results):
        box = box.tolist() if hasattr(box, "tolist") else box
        sc = float(sc)
        x0, x1 = min(p[0] for p in box), max(p[0] for p in box)
        y0, y1 = min(p[1] for p in box), max(p[1] for p in box)
        share = arabic_share(raw)
        lt, ls = ("", 0.0)
        if mode == "mix" or sc < 0.6 or share < 0.5:
            lt, ls = read_latin(quad(img, box))
        if mode == "mix":
            use_latin = bool(lt) and (share < 0.5 or ls >= sc + 0.05) and arabic_share(lt) < 0.2
        else:
            use_latin = bool(lt) and ls >= 0.8 and (NUM.match(lt) or share < 0.3) and ls > sc
        if use_latin:
            lines.append(Line(box, lt, ls, False))
        elif raw.strip() and sc >= 0.3:
            text, main, cells = arabic_line(img, box, raw, chars)
            lines.append(Line(main, text, sc, True))
            lines.extend(cells)
    return lines


# ---------------------------------------------------------------- mise en page

def layout(lines: list[Line], img=None) -> tuple[str, bool]:
    """Lignes -> texte : rangées (même hauteur), cellules séparées par une tabulation, paragraphes."""
    if not lines:
        return "", False
    rtl = sum(l.rtl for l in lines) > len(lines) / 2
    # Inclinaison de la page : angle médian du bord haut des lignes longues.
    angles = [np.arctan2(l.box[1][1] - l.box[0][1], l.box[1][0] - l.box[0][0])
              for l in lines if l.box[1][0] - l.box[0][0] > 4 * l.h]
    slope = float(np.tan(np.median(angles))) if angles else 0.0
    band = {}
    for l in lines:                       # hauteur réelle et centre « redressé » de chaque ligne
        p = np.array(l.box, dtype=float)
        hh = (np.linalg.norm(p[0] - p[3]) + np.linalg.norm(p[1] - p[2])) / 2
        cx, cy = p[:, 0].mean(), p[:, 1].mean()
        band[id(l)] = (cy - slope * cx, hh)
    med = float(np.median([b[1] for b in band.values()])) or 1.0
    rows: list[list[Line]] = []
    for l in sorted(lines, key=lambda l: band[id(l)][0]):
        c, hh = band[id(l)]
        if rows:
            rc = np.mean([band[id(m)][0] for m in rows[-1]])
            if abs(c - rc) < 0.45 * min(hh, med):
                rows[-1].append(l)
                continue
        rows.append([l])
    out, prev = [], None
    for row in rows:
        row.sort(key=lambda l: -l.x1 if rtl else l.x0)
        parts = [row[0].text]
        for a, b in zip(row, row[1:]):
            gap = (a.x0 - b.x1) if rtl else (b.x0 - a.x1)
            sep = gap > 1.5 * med or (img is not None and ruled_between(img, a, b))
            parts.append(("\t" if sep else " ") + b.text)
        c = np.mean([band[id(l)][0] for l in row])
        if prev is not None and c - prev > 1.9 * med:      # interligne nettement plus grand : nouveau paragraphe
            out.append("")
        out.append("".join(parts))
        prev = c
    return "\n".join(out), rtl


def ruled_between(img, a: Line, b: Line) -> bool:
    """Un trait vertical de tableau entre deux blocs voisins de la même rangée ?"""
    x0, x1 = sorted((a.x1, b.x0) if a.x1 <= b.x0 else (b.x1, a.x0))
    if x1 - x0 < 2:
        return False
    y0, y1 = max(a.y0, b.y0), min(a.y1, b.y1)
    if y1 - y0 < 6:
        return False
    _, rules = ink_span(crop(img, x0, x1, y0, y1))
    return bool(rules)


# ---------------------------------------------------------------- fichiers

def load_pages(paths: list[str]):
    """Rend chaque page (PDF, image, TIFF multipage) en tableau BGR, avec son nom."""
    for path in paths:
        name = Path(path).name
        if path.lower().endswith(".pdf"):
            pdf = pdfium.PdfDocument(path)
            try:
                for i in range(len(pdf)):
                    pil = pdf[i].render(scale=PDF_DPI / 72).to_pil().convert("RGB")
                    yield f"{name} · p. {i + 1}", cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
            finally:
                pdf.close()
        else:
            with Image.open(path) as im:
                frames = list(ImageSequence.Iterator(im))
                for i, fr in enumerate(frames):
                    pil = ImageOps.exif_transpose(fr.convert("RGB"))
                    label = name if len(frames) == 1 else f"{name} · p. {i + 1}"
                    yield label, cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def count_pages(paths: list[str]) -> int:
    n = 0
    for path in paths:
        if path.lower().endswith(".pdf"):
            pdf = pdfium.PdfDocument(path)
            n += len(pdf)
            pdf.close()
        else:
            with Image.open(path) as im:
                n += getattr(im, "n_frames", 1)
    return n


def is_rtl(s: str) -> bool:
    return arabic_share(s) >= 0.5


def write_files(text: str, stem: str) -> list[str]:
    out = Path(tempfile.mkdtemp(prefix="awiidev-ocr-"))
    txt = out / f"{stem}.txt"
    txt.write_text(text.rstrip() + "\n", encoding="utf-8")

    doc = Document()
    first = True
    for line in text.splitlines():
        m = PAGE_MARK.match(line.strip())
        if m:
            if not first:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            first = False
            doc.add_heading(f"Page {m.group(1)}", level=2)
            continue
        first = False
        p = doc.add_paragraph()
        run = p.add_run(line)
        if is_rtl(line):
            p._p.get_or_add_pPr().append(OxmlElement("w:bidi"))
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            run._r.get_or_add_rPr().append(OxmlElement("w:rtl"))
    docx = out / f"{stem}.docx"
    doc.save(docx)
    return [str(txt), str(docx)]


# ---------------------------------------------------------------- affichage

def preview(img, max_w: int = 1100) -> tuple[str, int, int]:
    h, w = img.shape[:2]
    f = min(1.0, max_w / w)
    small = cv2.resize(img, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else img
    ok, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 82])
    return base64.b64encode(buf.tobytes()).decode(), w, h


def sheet(page) -> str:
    b64, w, h = page["img"]
    polys = "".join(
        f'<polygon class="{"low" if l.score < LOW else "ok"}" points="{" ".join(f"{x:.0f},{y:.0f}" for x, y in l.box)}"/>'
        for l in page["lines"]
    )
    return (f'<div class="aw-sheet"><img alt="{html.escape(page["name"])}" src="data:image/jpeg;base64,{b64}">'
            f'<svg viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">{polys}</svg></div>')


def board(pages, shown: int, total: int, elapsed: float, finished: bool) -> str:
    if not pages:
        return EMPTY
    lines = [l for p in pages for l in p["lines"]]
    words = sum(len(l.text.split()) for l in lines)
    conf = sum(l.score for l in lines) / len(lines) if lines else 0
    low = [(i + 1, l) for i, p in enumerate(pages) for l in p["lines"] if l.score < LOW]
    state = '<span class="aw-live">Terminé</span>' if finished else f'<span class="aw-live">Lecture… page {len(pages)} / {total}</span>'
    meter = (f'<div class="aw-meter">{state}<span>Pages <b>{len(pages)}</b></span><span>Lignes <b>{len(lines)}</b></span>'
             f'<span>Mots <b>{words}</b></span><span>Confiance <b>{conf:.0%}</b></span>'
             f'<span>À vérifier <b>{len(low)}</b></span><span>Temps <b>{elapsed:.0f} s</b></span></div>')
    page = pages[min(shown, len(pages)) - 1]
    legend = ('<div class="aw-legend"><span><i class="ok"></i>Ligne lue</span>'
              f'<span><i class="low"></i>À vérifier (confiance &lt; {LOW:.0%})</span>'
              f'<span style="margin-inline-start:auto">{html.escape(page["name"])}</span></div>')
    check = ""
    if low and finished:
        items = "".join(f'<p dir="auto"><span>p. {n}</span>{html.escape(l.text)}</p>' for n, l in low[:8])
        more = f"<p><span>… et {len(low) - 8} autres</span></p>" if len(low) > 8 else ""
        check = f'<div class="aw-check"><b>Lignes à relire</b>{items}{more}</div>'
    return f'<div class="aw-board">{meter}{legend}{sheet(page)}{check}</div>'


EMPTY = ('<div class="aw-empty3"><b>Déposez un scan, une photo ou un PDF.</b>'
         "Le texte apparaît ici page par page, et chaque ligne lue est surlignée sur la page."
         '<p dir="rtl" lang="ar" class="aw-ar" style="margin-top:8px">ضع صورة أو مستنداً ممسوحاً، ويظهر النص هنا صفحة بصفحة.</p></div>')


# ---------------------------------------------------------------- actions

def run(paths, mode_label):
    if not paths:
        raise gr.Error("Ajoutez d'abord un scan, une photo ou un PDF.")
    paths = [p if isinstance(p, str) else p.name for p in paths]
    try:
        total = count_pages(paths)
    except Exception:
        raise gr.Error("Un des fichiers n'est pas une image ou un PDF lisible.")
    limit = MAX_PAGES if FULL else DEMO_PAGES
    if total > limit:
        msg = f"La démo lit {DEMO_PAGES} pages à la fois." if not FULL else f"{MAX_PAGES} pages au plus par lecture."
        raise gr.Error(f"{msg} Vos fichiers en contiennent {total}.")
    mode = MODES[mode_label]
    t0 = time.time()
    pages, texts = [], []
    hide = gr.update(visible=False)
    yield board([], 1, total, 0, False), "", None, pages, hide
    for name, img in load_pages(paths):
        lines = read_page(img, mode)
        text, rtl = layout(lines, img)
        pages.append({"name": name, "lines": lines, "img": preview(img), "rtl": rtl})
        texts.append(text)
        joined = texts[0] if len(texts) == 1 else "\n\n".join(f"— Page {i} —\n{t}" for i, t in enumerate(texts, 1))
        yield board(pages, len(pages), total, time.time() - t0, False), joined, None, pages, hide

    if not any(p["lines"] for p in pages):
        raise gr.Error("Aucun texte trouvé. Essayez un scan plus net, ou l'autre langue.")
    stem = Path(paths[0]).stem or "texte"
    rtl = sum(p["rtl"] for p in pages) > len(pages) / 2
    slider = gr.update(visible=len(pages) > 1, maximum=max(2, len(pages)), value=1)
    yield (board(pages, 1, total, time.time() - t0, True), gr.update(value=joined, rtl=rtl),
           write_files(joined, stem), pages, slider)


def show(pages, n):
    if not pages:
        return gr.update()
    return board(pages, int(n), len(pages), 0, True).replace("<span>Temps <b>0 s</b></span>", "")


def refresh(text, paths):
    if not text.strip():
        raise gr.Error("Il n'y a pas encore de texte.")
    stem = Path(paths[0] if isinstance(paths[0], str) else paths[0].name).stem if paths else "texte"
    gr.Info("Fichiers mis à jour avec vos corrections.")
    return write_files(text, stem)


# ---------------------------------------------------------------- interface

with gr.Blocks(title="Scans en texte — AwiiDev") as demo:
    gr.HTML(kit.header("Scans en texte"), elem_classes="aw-html")
    gr.HTML(
        elem_classes="aw-html",
        value=kit.hero(
            "Scans et photos",
            "Vos scans, en texte modifiable.",
            "Courriers, factures, contrats, pages de livres : déposez un scan, une photo ou un PDF scanné. "
            "Le texte ressort ligne par ligne, en français, en arabe ou les deux, avec les chiffres à leur place. "
            "Les passages douteux sont surlignés pour que vous les vérifiiez.",
            "حوّل الصور والمستندات الممسوحة إلى نص قابل للتعديل، بالعربية والفرنسية، مع الأرقام في مكانها.",
            pill="full" if FULL else "pro",
        ),
    )
    if not FULL:
        gr.HTML(kit.pro_notice(f"Cette démo lit {DEMO_PAGES} pages à la fois."), elem_classes="aw-html")

    pages = gr.State([])
    with gr.Row(equal_height=False):
        with gr.Column(scale=2, min_width=300, elem_classes="aw-tray"):
            gr.HTML('<div class="aw-tray-t">Le bac · الملفات</div>', elem_classes="aw-html")
            src = gr.File(label="Scans, photos ou PDF · صور أو PDF", file_count="multiple",
                          file_types=["image", ".pdf", ".tif", ".tiff"], type="filepath")
            mode = gr.Radio(list(MODES), value="Français, anglais…", label="Langue du document · لغة المستند")
            go = gr.Button("Lire le texte", variant="primary", size="lg")
        with gr.Column(scale=3):
            view = gr.HTML(EMPTY, elem_classes="aw-html")
            pick = gr.Slider(1, 2, value=1, step=1, label="Page affichée", visible=False)
    out = gr.Textbox(label="Texte · النص (modifiable)", lines=16, max_lines=40, buttons=["copy"],
                     interactive=True, elem_classes="aw-out")
    with gr.Row():
        files = gr.File(label="Téléchargements (TXT, Word)", file_count="multiple", interactive=False, scale=3)
        again = gr.Button("Mettre à jour les fichiers avec mes corrections", scale=1)

    gr.HTML(
        elem_classes="aw-html",
        value=kit.footer(
            [
                ("RapidOCR", "Apache 2.0", "https://github.com/RapidAI/RapidOCR"),
                ("PaddleOCR (modèles PP-OCR)", "Apache 2.0", "https://github.com/PaddlePaddle/PaddleOCR"),
                ("ONNX Runtime", "MIT", "https://github.com/microsoft/onnxruntime"),
                ("OpenCV", "Apache 2.0", "https://github.com/opencv/opencv-python"),
                ("pypdfium2", "Apache 2.0 / BSD-3", "https://github.com/pypdfium2-team/pypdfium2"),
                ("python-docx", "MIT", "https://github.com/python-openxml/python-docx"),
                ("python-bidi", "LGPL 3.0", "https://github.com/MeirKriheli/python-bidi"),
                ("Gradio", "Apache 2.0", "https://github.com/gradio-app/gradio"),
            ]
        ),
    )

    go.click(run, [src, mode], [view, out, files, pages, pick], concurrency_limit=1)
    pick.change(show, [pages, pick], view)
    again.click(refresh, [out, src], files)


if __name__ == "__main__":
    kit.launch(demo, skin="atelier")
