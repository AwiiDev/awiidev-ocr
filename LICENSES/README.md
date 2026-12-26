# Licences des projets utilisés

| Projet | Rôle | Licence | Fichier |
|---|---|---|---|
| [RapidOCR](https://github.com/RapidAI/RapidOCR) — © RapidOCR Authors | moteur de lecture (détection et reconnaissance des lignes) | Apache 2.0 | `Apache-2.0.txt` |
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), modèles PP-OCRv6 et PP-OCRv5 arabe — © Baidu / PaddleOCR | modèles de lecture | Apache 2.0 | `Apache-2.0.txt`, `rapidocr-MODEL_LICENSES.md` |
| [ONNX Runtime](https://github.com/microsoft/onnxruntime) — © Microsoft | calcul des modèles sur processeur | MIT | `onnxruntime-MIT.txt` |
| [OpenCV](https://opencv.org) / [opencv-python](https://github.com/opencv/opencv-python) | traitement des images | Apache 2.0 / MIT | `opencv-LICENSE-3RD-PARTY.txt`, `opencv-python-MIT.txt` |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (PDFium) | lecture des PDF scannés | BSD-3 / Apache 2.0 | `pypdfium2-BSD-3.txt` |
| [python-docx](https://github.com/python-openxml/python-docx) — © Steve Canny | export Word | MIT | `python-docx-MIT.txt` |
| [lxml](https://lxml.de) | utilisé par python-docx | BSD-3 | `lxml-BSD-3.txt` |
| [python-bidi](https://github.com/MeirKriheli/python-bidi) | ordre de lecture de l'arabe | LGPL 3.0 | `python-bidi-LGPL-3.0.txt`, `GPL-3.0.txt` |
| [Shapely](https://github.com/shapely/shapely), [pyclipper](https://github.com/fonttools/pyclipper) | contours des lignes de texte | BSD-3, MIT | `shapely-BSD-3.txt`, `pyclipper-MIT.txt` |
| [Pillow](https://github.com/python-pillow/Pillow) | ouverture des images | MIT-CMU | `pillow-MIT-CMU.txt` |
| [Gradio](https://github.com/gradio-app/gradio) | interface web | Apache 2.0 | `Apache-2.0.txt` |

Les modèles sont téléchargés au premier lancement par RapidOCR (environ 40 Mo) ; ils ne sont pas
modifiés. python-bidi est utilisé tel quel, comme bibliothèque séparée : il peut être remplacé par
une autre version compatible, comme le permet la LGPL.

Ces mentions doivent rester avec l'outil. La relecture des chiffres dans les lignes arabes, la mise
en page (rangées, colonnes, paragraphes), le surlignage « à vérifier », les exports TXT / Word et
l'interface sont écrits par AwiiDev.
