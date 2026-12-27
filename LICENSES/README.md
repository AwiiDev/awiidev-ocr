# Licences of the projects used

| Project | Role | Licence | File |
|---|---|---|---|
| [RapidOCR](https://github.com/RapidAI/RapidOCR) — © RapidOCR Authors | reading engine (line detection and recognition) | Apache 2.0 | `Apache-2.0.txt` |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), PP-OCRv6 and PP-OCRv5 Arabic models — © Baidu / PaddleOCR | reading models | Apache 2.0 | `Apache-2.0.txt`, `rapidocr-MODEL_LICENSES.md` |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) — © Microsoft | running the models on the processor | MIT | `onnxruntime-MIT.txt` |
| [OpenCV](https://opencv.org) / [opencv-python](https://github.com/opencv/opencv-python) | image processing | Apache 2.0 / MIT | `opencv-LICENSE-3RD-PARTY.txt`, `opencv-python-MIT.txt` |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) | reading scanned PDFs | BSD-3 / Apache 2.0 | `pypdfium2-BSD-3.txt` |
| [python-docx](https://github.com/python-openxml/python-docx) — © Steve Canny | Word export | MIT | `python-docx-MIT.txt` |
| [lxml](https://lxml.de) | used by python-docx | BSD-3 | `lxml-BSD-3.txt` |
| [python-bidi](https://github.com/MeirKriheli/python-bidi) | Arabic reading order | LGPL 3.0 | `python-bidi-LGPL-3.0.txt`, `GPL-3.0.txt` |
| [Shapely](https://github.com/shapely/shapely), [pyclipper](https://github.com/fonttools/pyclipper) | text line outlines | BSD-3, MIT | `shapely-BSD-3.txt`, `pyclipper-MIT.txt` |
| [Pillow](https://github.com/python-pillow/Pillow) | opening images | MIT-CMU | `pillow-MIT-CMU.txt` |
| [Gradio](https://github.com/gradio-app/gradio) | web interface | Apache 2.0 | `Apache-2.0.txt` |

The models are downloaded on first launch by RapidOCR (about 40 MB); they are not
modified. python-bidi is used as is, as a separate library: it can be replaced with
another compatible version, as the LGPL allows.

These notices must stay with the tool. Re-reading digits in Arabic lines, the layout
(rows, columns, paragraphs), the "to check" highlighting, the TXT / Word exports and
the interface are written by AwiiDev.
