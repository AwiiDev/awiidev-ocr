---
title: Scan to Text (OCR) — AwiiDev
emoji: 📄
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
license: other
short_description: Your scans to editable text, French and Arabic. Free.
---

# Scan to Text (OCR) — AwiiDev

Letters, invoices, contracts, delivery notes, book pages: drop in a scan, a photo or a scanned PDF,
and get back **editable** text, in **French, Arabic, or both on the same page**.
Everything runs on your machine: no file is sent to the internet.

![Scan to Text](screenshots/cover.webp)

## What it does

- Reads **images** (JPG, PNG, WebP, multipage TIFF) and **scanned PDFs**, several files at once.
- Shows the page with **every line it read highlighted**; uncertain lines are highlighted in orange
  and listed under "Lines to check".
- Keeps the useful layout: rows, **table columns** (separated by tabs, ready to paste
  into Excel), paragraphs.
- **Arabic**: letters are read by the Arabic model; **digits, dates and amounts**, which that
  model often misses, are re-read in the gaps it leaves and put back in place.
- **Arabic + French**: each line is read in both languages and the better reading is kept.
- The text stays **editable**; the **TXT** and **Word** files (right-to-left for Arabic) are
  rebuilt with your corrections in one click.

## Quality in practice

On our test pages (skewed scans, grain, JPEG), at 250–300 dpi:

| Document | Result |
|---|---|
| French (letter, price table) | exact text and amounts |
| Arabic in Arial, Tahoma, Simplified Arabic | exact letters, dates and amounts, except for rare punctuation marks |
| Bilingual document (delivery note) | both languages kept, line by line |
| Arabic in a calligraphic font (Traditional Arabic) | partial reading: lines highlighted "to check" |

Expect 7 to 15 seconds per page on an 8-core processor.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # then open http://127.0.0.1:7860
```

The models (about 40 MB) download on first launch; after that everything works offline.

## Settings (environment variables)

| Variable | Purpose | Default |
|---|---|---|
| `AWIIDEV_THREADS` | number of processor cores used | all |

## Screenshots

![Reading a bilingual PDF](screenshots/01-ocr.webp)

![Editable text](screenshots/02-texte.webp)

| Home | Mobile (Arabic) |
|---|---|
| ![Home](screenshots/03-accueil.webp) | ![Mobile](screenshots/04-mobile.webp) |

The documents in the screenshots are fictitious. The interface is in French and Arabic, following your browser language.

## 100% free, not for resale

You can use it freely, for personal or professional purposes.
You may not resell it, or offer it as a paid product under another name. See [LICENSE.md](LICENSE.md).

## Licences

RapidOCR and PaddleOCR's PP-OCR models (Apache 2.0), ONNX Runtime (MIT), OpenCV (Apache 2.0),
pypdfium2 (BSD-3 / Apache 2.0), python-docx (MIT), python-bidi (LGPL 3.0), Gradio (Apache 2.0).
Full texts in [LICENSES](LICENSES/).

## Contact

[awiidev.site](https://awiidev.site) · [Facebook](https://facebook.com/awiidev) · [GitHub](https://github.com/AwiiDev) · WhatsApp +213 660 90 51 35
