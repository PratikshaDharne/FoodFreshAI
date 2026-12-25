<p align="center">
  <img src="docs/images/logo.svg" alt="FoodFresh AI logo" width="140"/>
</p>

<h1 align="center">🌿 FoodFresh AI</h1>

<h3 align="center">Deep-Learning Food Recognition and Freshness Detection</h3>

<p align="center"><em>Photograph your produce, see what it is and how fresh it looks,<br/>know what to eat first, and waste less food.</em></p>

<p align="center">
  <img src="docs/badges/python.svg" alt="Python"/> <img src="docs/badges/pytorch.svg" alt="PyTorch"/> <img src="docs/badges/tensorflow.svg" alt="TensorFlow"/> <img src="docs/badges/fastapi.svg" alt="FastAPI"/> <img src="docs/badges/mysql.svg" alt="MySQL"/> <img src="docs/badges/streamlit.svg" alt="Streamlit"/> <img src="docs/badges/status.svg" alt="Status"/>
</p>

<p align="center">
  <b>🏷️ Area:</b> Deep Learning · Computer Vision · Food Sustainability<br/><br/>
  <b>👤 Developer:</b> <i>Your Name</i> &nbsp;|&nbsp; <b>🎓 Batch / College:</b> <i>Your Batch</i>
</p>

---

## 📑 Table of Contents

1. [Problem Statement](#-problem-statement)
2. [Proposed Solution](#-proposed-solution)
3. [Key Objectives](#-key-objectives)
4. [System Architecture](#-system-architecture)
5. [Tech Stack](#-tech-stack)
6. [Datasets](#-datasets)
7. [Data Processing](#-data-processing)
8. [Models Trained](#-models-trained)
9. [Results](#-results)
10. [Project Structure](#-project-structure)
11. [How to Run](#-how-to-run)
12. [Core Module](#-analysis-module-core-of-the-project)
13. [Features Overview](#-features-overview)
14. [Future Scope](#-future-scope)
15. [Conclusion](#-conclusion)
16. [Credits](#-credits)

---

## 🎯 Problem Statement

Households throw away food because they forget what they have, cannot judge how long it will last, and do not know what to use first.

- 🍌 **Freshness is judged by eye**, and people judge it differently
- ⏳ **Shelf life varies** with the food and with storage (counter or fridge)
- 🧠 **Items get forgotten** until they spoil
- 🍳 **Ideas run out** for using food that is close to going off
- 🌍 **Waste has a cost** in money, water and greenhouse gases

## 💡 Proposed Solution

FoodFresh AI is a web application. The user uploads or takes a photo, and two neural networks analyse it.

| Part | What it does |
|---|---|
| 🔎 **Food recognition** | PyTorch CNN names the food (28 types) and shows its top 3 guesses |
| 🌿 **Freshness detection** | TensorFlow CNN estimates fresh or rotten, with a heat map of what influenced it |
| ⏳ **Shelf life** | Rule-based days remaining from food, storage, age and freshness |
| 🥇 **Eat First engine** | Ranks pantry items by urgency |
| 🧰 **Tools** | Recipes, FreshoBuddy assistant, barcode and label scanning, impact analytics |

## 🎯 Key Objectives

- Use both **PyTorch** and **TensorFlow** in one working product
- Apply transfer learning and fine-tuning to real images
- Evaluate without data leakage, and also test on an outside dataset
- Explain the freshness prediction visually
- Let the user correct wrong predictions, and store the correction
- Keep machine learning and simple rules clearly separated
- Provide a secure multi-user app with a clean interface

---

## 🏗️ System Architecture

<p align="center"><img src="docs/images/architecture.png" alt="Layered architecture" width="640"/></p>

### Offline ML pipeline

<p align="center"><img src="docs/images/ml-pipeline.png" alt="ML pipeline" width="820"/></p>

### Layer responsibilities

| Layer | Modules | Responsibility |
|---|---|---|
| 🖥️ **1 Presentation** | `frontend/app.py`, `frontend/views/` | Streamlit screens and styling |
| 🔌 **2 API** | `backend/app/routers/` | Four routers: `auth`, `analyze`, `pantry`, `extras` |
| ⚙️ **3 Intelligence and services** | `ml/inference.py`, `backend/app/services/` | Model inference, rules, recipes, chat, barcode and OCR |
| 🗄️ **4 Data** | MySQL, `ml/artifacts/` | Users, pantry, predictions, chat; trained models and metrics |

### Request flow of one analysis

```text
Photo upload -> API (token check, image validation)
             -> PyTorch predicts the food   +   TensorFlow predicts freshness and heat map
             -> Rules compute expiry date and Eat First priority
             -> Prediction logged in MySQL  -> Result shown -> "Save to Pantry"
```

---

## 🧰 Tech Stack

| Technology | Used for |
|---|---|
| **Python 3.11 / 3.12** | All code |
| **PyTorch + torchvision** | Food recognition (ResNet-18) |
| **TensorFlow / Keras** | Freshness classification (MobileNetV2) |
| **FastAPI + Uvicorn** | REST API with interactive docs at `/docs` |
| **Pydantic** | Request validation |
| **MySQL + SQLAlchemy + PyMySQL** | Storage in 4 tables: `users`, `pantry_items`, `predictions`, `chat_messages` |
| **PyJWT + bcrypt** | Login tokens and password hashing |
| **Streamlit + Plotly** | Frontend and charts |
| **OpenCV** | Barcode decoding |
| **Tesseract (optional)** | Label text and date reading |
| **Open Food Facts** | Product lookup by barcode (needs internet) |
| **Groq (optional)** | Open-ended chat answers; the assistant works without it |
| **scikit-learn, NumPy, Pillow** | Metrics and image handling |
| **pytest** | Automated tests |

---

## 🗂️ Datasets

| Dataset | Used for | Size used |
|---|---|---|
| [Fruits-360](https://github.com/fruits-360/fruits-360-100x100) (CC BY-SA 4.0) | Food recognition | Sampled from the 28 selected food types |
| [Fresh and rotten fruits](https://github.com/Bangkit-JKT2-D/fruits-fresh-rotten-classification) | Freshness; also real photos for recognition | 13,599 images (apple, banana, orange) |
| [External test photos](https://github.com/laoneya31/IAT360-Group-18) | Outside check of the freshness model only | 464 fruit crops |

> ⚠️ **Honest note:** the training images are mostly clean, plain-background photos. Image datasets are not redistributed in this repository; `scripts/download_data.py` downloads them.

---

## 🔬 Data Processing

**Food recognition**
- Fruit and vegetable varieties are merged into 28 food classes
- The white studio background is randomly replaced, so the network relies less on it
- Random crop, flip, rotation and colour jitter at 128 × 128
- Square-root class weights and label smoothing

**Freshness**
- Images resized to 160 × 160
- Flips, brightness, contrast, saturation and random crop
- **Split by source photo** (70 / 15 / 15), so rotated or noisy copies of one picture never cross splits

---

## 🤖 Models Trained

| | Food recognition | Freshness |
|---|---|---|
| Framework | PyTorch | TensorFlow / Keras |
| Architecture | ResNet-18 | MobileNetV2 |
| Transfer learning | ImageNet weights; layer3, layer4 and head trained | ImageNet weights; head first, then last 40 layers |
| Optimiser | AdamW, cosine schedule | Adam (1e-3, then 3e-5) |
| Epochs | 4 | 3 + 4 |
| Images | 12,455 train · 2,172 validation | 9,531 train · 2,034 validation · 2,034 test |
| Output | 28 classes | Probability of rotten |

Freshness labels come from that probability: **Fresh** below 0.2, **Semi-Fresh** from 0.2 to 0.6, **Rotten** from 0.6. Semi-Fresh is an uncertain band, not a separately trained class.

**Explainability:** a class activation map shows which image regions drove the freshness score.

<p align="center">
<img src="docs/images/food-training.png" alt="Food training curve" width="49%"/>
<img src="docs/images/freshness-training.png" alt="Freshness training curve" width="49%"/>
</p>

---

## 📊 Results

| Measure | Value |
|---|---|
| Food recognition, validation accuracy | **95.3 %** (macro-F1 0.955) |
| Freshness, test accuracy | **98.7 %** |
| Freshness, precision / recall / F1 (rotten) | 0.997 / 0.980 / 0.989 |
| Freshness, ROC-AUC | 0.999 |
| Freshness on the outside dataset | 75.6 % accuracy, ROC-AUC 0.914, precision 0.35, recall 0.91 |

<p align="center">
<img src="docs/images/confusion-test.png" alt="Confusion matrix, test" width="40%"/>
<img src="docs/images/confusion-external.png" alt="Confusion matrix, outside data" width="40%"/>
</p>

### Read these numbers correctly
- **The outside-dataset accuracy (75.6 %) is below the 86.2 % you would get by always answering "fresh"**, because most of those crops are fresh. The model finds 91 % of rotten fruit there but raises many false alarms.
- Food accuracy is a validation score (also used to pick the best epoch) on mostly studio images, so it is optimistic.
- On 11 everyday photos of supported foods, the top guess was right 6 times and the top 3 contained the answer 10 times.
- Freshness was trained only on apples, bananas and oranges. Other foods are labelled experimental in the app.
- A photo cannot show whether food is safe to eat.

---

## 📁 Project Structure

```text
FoodFreshAI/
├── README.md · requirements.txt · .env.example · run.bat · run.sh
├── Dockerfile · docker-compose.yml
├── backend/app/
│   ├── main.py · config.py · db.py · schemas.py · security.py
│   ├── routers/        # auth, analyze, pantry, extras
│   ├── services/       # rules, recipes, buddy, packaged
│   └── data/           # recipes.json
├── ml/
│   ├── train_food_torch.py · train_freshness_tf.py · evaluate_external.py
│   ├── common.py · inference.py
│   └── artifacts/      # trained models and metrics
├── frontend/           # app.py, views/, styles/, static/
├── database/           # create_user.sql, schema.sql
├── docs/               # images and badges for this README
├── scripts/            # download_data.py, build_css.sh
└── tests/              # test_api.py
```

---

## 🚀 How to Run

**Requirements:** Python 3.11 or 3.12 and a running MySQL 8 server. The trained models are included.

**1. Create a virtual environment and install packages**

```bash
python -m venv .venv
# Windows (Command Prompt):
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

**2. Create the database.** Run `database/create_user.sql` as the MySQL root user (for example in MySQL Workbench). The app creates the tables itself.

**3. Configure settings.** Copy `.env.example` to `.env` and set `JWT_SECRET`:

```env
DATABASE_URL=mysql+pymysql://foodfresh:foodfresh@127.0.0.1:3306/foodfresh
JWT_SECRET=put-a-long-random-string-here
GROQ_API_KEY=                 # optional
```

**4. Start the application**

```bash
run.bat          # Windows
./run.sh         # Linux / macOS
```

Open **http://localhost:8501** (API docs at http://localhost:8000/docs, health check at `/api/health`).

**Docker (alternative):** `docker compose up --build`

**Optional commands**

```bash
python scripts/download_data.py            # download datasets (several GB)
python -m ml.train_freshness_tf            # retrain freshness model
python -m ml.evaluate_external             # outside-dataset check
python -m ml.train_food_torch --epochs 4   # retrain food model
python -m pytest -q tests                  # run tests
```

> 🔒 Change the default database password before any shared deployment.

---

## 🔍 Analysis Module (core of the project)

| Input | Meaning |
|---|---|
| Photo | Upload a file or use the camera (up to 8 MB) |
| Storage | Countertop or refrigerated |
| Days since purchase | 0 to 14 in the app |
| Food correction (optional) | Override a wrong or uncertain guess |

**What happens next:** the food model returns its top 3 guesses. Below 50 % confidence the app asks you to choose the food. The freshness model returns a score and heat map, then rules work out days remaining and the Eat First tier.

<p align="center"><img src="docs/images/analyze.jpg" alt="Analyze Food screen" width="760"/></p>

---

## ✨ Features Overview

**Screens:** Landing · Login / Register · Dashboard · Analyze Food · Packaged Foods · History · Expiry Alerts · Recipe Ideas · Impact Analytics · FreshoBuddy AI · Model Lab · Settings

- 📷 Upload or capture a photo
- 🥇 Eat First roadmap and expiry alerts
- 📦 Barcode, label OCR and manual entry for packaged food
- 🍳 46 recipes matched to your pantry
- 🌱 Estimated waste, CO₂e and water saved
- 📄 CSV export of pantry history
- 🧠 Model Lab with training curves and confusion matrix
- 🎭 36 avatar characters

<p align="center">
<img src="docs/images/landing.jpg" alt="Landing page" width="49%"/>
<img src="docs/images/dashboard.jpg" alt="Dashboard" width="49%"/>
</p>

### Strengths and limitations

| ✅ Strengths | ⚠️ Limitations |
|---|---|
| Two frameworks in one working product | Freshness covers three fruits reliably at best |
| Leakage-aware split and outside test | Weak precision on unfamiliar photos |
| Visual explanation of freshness | One item per photo |
| Predictions can be corrected and are logged | Shelf life is a rule, not a model |
| Token-based multi-user app | No password reset or rate limiting; meant for local use |

---

## 🔭 Future Scope

- Collect varied real-world freshness photos and more produce types
- Calibrate probabilities and choose thresholds on real data
- Add an object detector for multiple items in one photo
- Retrain from the corrections saved in the `predictions` table
- Deploy with HTTPS, rate limiting and a managed database

## 🏁 Conclusion

FoodFresh AI turns a single photo into a practical kitchen decision. It covers data preparation, transfer learning in PyTorch and TensorFlow, honest evaluation, visual explanation, a REST API, a MySQL database and a complete user interface. The main next step is better real-world training data.

---

## 🙏 Credits

- Concept, UI design, mascot and artwork: the original **FoodFresh AI** project by Anushka Pise and team. This version is a re-implementation on a different stack with newly trained models.
- Datasets as linked above; check their terms before commercial use.
- Plus Jakarta Sans (OFL) and Material Symbols (Apache 2.0) fonts.
