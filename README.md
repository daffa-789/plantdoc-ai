# PlantDoc AI

Local PlantVillage tomato leaf classifier built with MobileNetV2 transfer learning, LiteRT, and FastHTML. The interface is composed from Python FastTags and server-rendered routes; the project does not define separate HTML, CSS, or JavaScript frontend files. The stylesheet is embedded in Python, so the web interface loads without CDN assets.

## Structure

- `main.py` - localhost entry point
- `backend/` - FastHTML routes, configuration, and LiteRT inference
- `frontend/` - Python UI components and offline stylesheet
- `artifacts/models/` - trained `model.tflite`, `best.keras`, and `labels.json`
- `notebooks/` - Colab training notebook
- `docs/` - project documentation and presentation sources
- `slides/` - rendered presentation assets

## Run locally

Use Python 3.12 or 3.13 for the local FastHTML/LiteRT application. The Colab notebook enforces the same version range and installs TensorFlow's official CUDA extra when an NVIDIA GPU is available.

Install dependencies into a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Open `http://127.0.0.1:5000`.

## Model variants

Two Colab notebooks produce compatible LiteRT exports:

- `plantdoc_unknow/` contains the five-class model: four tomato target classes plus `unknown`. Unknown combines other PlantVillage labels and CIFAR-10 non-plant examples. It can reject examples resembling that training class, but it cannot guarantee rejection of every unfamiliar image.
- `plantdoc/` is reserved for the four-class model without `unknown`. It always predicts one of the four tomato classes. Low confidence is shown as uncertain; it is not an out-of-scope detector.

The web app reads `model.tflite` and `labels.json` from one model directory at startup. To use a variant directly from the project folder in PowerShell, set the directory before starting the app:

```powershell
$env:PLANTDOC_MODEL_DIR = ".\plantdoc_unknow"
python main.py
```

For the four-class export, use:

```powershell
$env:PLANTDOC_MODEL_DIR = ".\plantdoc"
python main.py
```

If the setting is omitted, the app uses `artifacts/models/`. Keep each model's `model.tflite` and `labels.json` together. The interface detects whether `unknown` is present and updates its class list, status, and scope explanation. The four-class app no longer uses a green-pixel heuristic to decide whether an image is a leaf.
