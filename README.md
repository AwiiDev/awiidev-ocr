---
title: Scans en texte (OCR) — AwiiDev
emoji: 📄
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
license: other
short_description: Vos scans en texte modifiable, FR et AR. Gratuit.
---

# Scans en texte (OCR) — AwiiDev

Courriers, factures, contrats, bons de livraison, pages de livres : déposez un scan, une photo ou un
PDF scanné, et récupérez le texte **modifiable**, en **français, arabe ou les deux sur la même page**.
Tout se passe sur la machine : aucun fichier n'est envoyé sur internet.

![Scans en texte](screenshots/cover.webp)

## Ce que fait l'outil

- Lit les **images** (JPG, PNG, WebP, TIFF multipage) et les **PDF scannés**, plusieurs fichiers à la fois.
- Montre la page avec **chaque ligne lue surlignée** ; les lignes peu sûres sont surlignées en orange
  et listées dans « Lignes à relire ».
- Garde la mise en page utile : rangées, **colonnes de tableau** (séparées par des tabulations, prêtes
  à coller dans Excel), paragraphes.
- **Arabe** : les lettres sont lues par le modèle arabe ; les **chiffres, dates et montants**, que ce
  modèle oublie souvent, sont relus dans les blancs qu'il laisse puis remis à leur place.
- **Arabe + français** : chaque ligne est lue dans les deux langues et la meilleure lecture est gardée.
- Le texte reste **modifiable** ; les fichiers **TXT** et **Word** (droite à gauche pour l'arabe) sont
  refaits avec vos corrections en un clic.

## Qualité, en pratique

Sur nos pages de test (scans penchés, grain, JPEG), à 250–300 dpi :

| Document | Résultat |
|---|---|
| Français (lettre, tableau de prix) | texte et montants exacts |
| Arabe en Arial, Tahoma, Simplified Arabic | lettres, dates et montants exacts, sauf de rares signes de ponctuation |
| Document bilingue (bon de livraison) | les deux langues gardées, ligne par ligne |
| Arabe en police calligraphique (Traditional Arabic) | lecture partielle : lignes surlignées « à vérifier » |

Comptez 7 à 15 secondes par page sur un processeur à 8 cœurs.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # puis ouvrir http://127.0.0.1:7860
```

Les modèles (environ 40 Mo) sont téléchargés au premier lancement, puis tout fonctionne hors ligne.

## Réglages (variables d'environnement)

| Variable | Rôle | Par défaut |
|---|---|---|
| `AWIIDEV_THREADS` | nombre de cœurs du processeur utilisés | tous |

## Captures

![Lecture d'un PDF bilingue](screenshots/01-ocr.webp)

![Texte modifiable](screenshots/02-texte.webp)

| Accueil | Mobile (arabe) |
|---|---|
| ![Accueil](screenshots/03-accueil.webp) | ![Mobile](screenshots/04-mobile.webp) |

Les documents des captures sont fictifs.

## Outil 100 % gratuit — non revendable

Vous pouvez l'utiliser librement, à titre personnel ou professionnel.
Il est interdit de le revendre, ou de le proposer payant sous un autre nom. Voir [LICENSE.md](LICENSE.md).

## Licences

RapidOCR et modèles PP-OCR de PaddleOCR (Apache 2.0), ONNX Runtime (MIT), OpenCV (Apache 2.0),
pypdfium2 (BSD-3 / Apache 2.0), python-docx (MIT), python-bidi (LGPL 3.0), Gradio (Apache 2.0).
Textes complets dans [LICENSES](LICENSES/).

## Contact

[awiidev.site](https://awiidev.site) · [Facebook](https://facebook.com/awiidev) · [GitHub](https://github.com/AwiiDev) · WhatsApp +213 660 90 51 35
