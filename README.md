# 🌿 FoodFresh AI — Deep-Learning Food Recognition & Freshness Detection

Upload or photograph fruit and vegetables. Two neural networks identify the food and judge its visible
freshness; the app then ranks what to eat first, suggests recipes and tracks avoided food waste.

**Stack:** PyTorch · TensorFlow/Keras · FastAPI · MySQL · Streamlit

## Architecture

```
Streamlit (8501) ──HTTP + JWT──▶ FastAPI (8000) ──SQLAlchemy──▶ MySQL
                                   ├─ PyTorch    ResNet-18    → which food (28 classes)
                                   ├─ TensorFlow MobileNetV2  → fresh vs rotten + activation map
                                   └─ Rules: shelf life, Eat-First priority, CO₂e / water
```

## Models and measured results

| Model | Framework | Data | Result |
|---|---|---|---|
| Food recognition, ResNet-18 transfer learning, layer3/4 fine-tuned | PyTorch | 12,455 train images (Fruits-360 + real photos of 3 fruits) | **95.3 %** validation accuracy, 0.955 macro-F1 |
| Freshness, MobileNetV2 transfer learning, two-phase fine-tuning | TensorFlow | 9,531 train / 2,034 val / 2,034 test | **98.7 %** test accuracy, 0.999 ROC-AUC |
| Same freshness model, photos from a **different dataset** (464 crops) | | | **75.6 %** accuracy, 0.91 ROC-AUC, rotten recall 0.91, precision 0.35 |

### Read these numbers correctly
- The test split is grouped by source photo, so augmented copies of one picture never appear in both train and test.
- Food accuracy is a **validation** figure (also used to pick the best epoch) on mostly studio images. Fruits-360
  has near-identical rotation frames on both sides of the split, so it is optimistic.
- On 11 everyday photos of supported foods from the original project, top-1 was right on 6 and top-3 on 10.
  That is why the app shows three guesses and lets the user correct them.
- Freshness was trained only on **apples, bananas and oranges**. It over-calls "rotten" on unfamiliar
  backgrounds and foods. The app labels other foods as experimental.
- "Semi-Fresh" is the model's uncertain band (p(rotten) 0.2–0.6), not a separately trained class.
- Shelf life and priority are transparent rules, not machine learning.
- A photo cannot tell whether food is safe to eat.

### Good next steps
More varied freshness data (cluttered backgrounds, more produce), probability calibration, an object detector
for multi-item photos, and retraining from the corrections stored in the `predictions` table.

## Run it

Needs Python 3.11 or 3.12 and MySQL 8 (MariaDB also works). The trained models are included.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   |   source .venv/bin/activate  (macOS/Linux)
pip install -r requirements.txt
mysql -u root -p < database/create_user.sql     # Windows PowerShell: run this in cmd or MySQL Workbench
copy .env.example .env            # cp on macOS/Linux, then set JWT_SECRET
run.bat                           # ./run.sh on macOS/Linux
```

App: http://localhost:8501 · API docs: http://localhost:8000/docs

**Docker instead:** `docker compose up --build`

**Optional:** install [Tesseract](https://github.com/tesseract-ocr/tesseract) for label OCR; set `GROQ_API_KEY`
for open-ended chat answers (without it FreshoBuddy is rule-based). Barcode lookup needs internet.

## Retrain the models

```bash
python scripts/download_data.py                 # several GB
python -m ml.train_freshness_tf                 # TensorFlow, about 15 min on 2 CPU cores
python -m ml.evaluate_external
python -m ml.train_food_torch --epochs 4        # PyTorch, about 30 min on 2 CPU cores
```

Exact numbers vary a little between machines and library versions.

## Tests

`python -m pytest -q tests` (uses SQLite; set `TEST_DATABASE_URL` to run against a MySQL **test** database).

## Project layout

```
backend/app/   FastAPI routes, ORM models, security, rules, services
ml/            training scripts, inference, trained models and metrics (artifacts/)
frontend/      Streamlit app, views, styles, static assets
database/      SQL setup and reference schema
scripts/ tests/
```

## Known limits
Signing in lasts until the browser tab is refreshed. There is no password reset or login rate limiting, and
the app is meant to run locally; add HTTPS and those protections before putting it online.

## Credits
- Concept, UI design, mascot and artwork: the original **FoodFresh AI** project by Anushka Pise and team.
  This is a re-implementation on a different stack with newly trained models.
- [Fruits-360](https://github.com/fruits-360/fruits-360-100x100) images (see its repository for the licence).
- Fresh/rotten images: [fruits-fresh-rotten-classification](https://github.com/Bangkit-JKT2-D/fruits-fresh-rotten-classification).
- External test photos: [IAT360-Group-18](https://github.com/laoneya31/IAT360-Group-18).
- Image datasets are not redistributed here; check their terms before commercial use.
- Plus Jakarta Sans (OFL) and Material Symbols (Apache 2.0) fonts.
