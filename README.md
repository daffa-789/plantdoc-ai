# PlantDoc AI

Four-class tomato leaf classifier built with MobileNetV2 transfer learning, LiteRT, and FastHTML. The interface is composed from Python FastTags and server-rendered routes; the project does not define separate HTML, CSS, or JavaScript frontend files. The stylesheet is embedded in Python, so the web interface loads without CDN assets.

## Structure

- `main.py` - localhost entry point
- `backend/` - FastHTML routes, configuration, and LiteRT inference
- `frontend/` - Python UI components and offline stylesheet
- `plantdoc/` - local four-class model (`model.tflite` and `labels.json`); model files are not committed
- `notebooks/rencana_fine_tuning_tanpa_unknown.ipynb` - Colab training notebook
- `notebooks/evaluasi_eksternal_plantcity_4kelas.ipynb` - external evaluation notebook
- `docs/` - project documentation and presentation sources
- `slides/` - rendered presentation assets

## Run locally

Use Python 3.12 or 3.13 for the local FastHTML/LiteRT application. Run the training notebook in Colab; it selects TensorFlow's CUDA extra when an NVIDIA GPU is available.

Install dependencies into a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Open `http://127.0.0.1:5000`.

## Model

The app loads the four-class LiteRT model from `plantdoc/` by default. It reads `model.tflite` and `labels.json` from one model directory at startup. To select a different local directory, set `PLANTDOC_MODEL_DIR` before starting the app.

The model predicts one of four conditions: healthy, early blight, late blight, or leaf mold. It does not have an out-of-scope class, so images from another disease or non-tomato plants may still receive one of these labels. Low scores are marked as uncertain.

## Dataset choice and limitations

The four-class training notebook uses the Hugging Face `manoela/plantvillage` dataset as its single source. This is enough for the current PlantVillage-based baseline and target classes. The Kaggle link discussed for this project is another PlantVillage distribution, so adding it without checking image hashes risks adding duplicates rather than useful field variety.

The current four-class model scored 29.6% top-1 accuracy on 1,458 external PlantCity field photos of the four target conditions. That is not strong enough to claim reliable field performance. Improving field use requires additional, independently sourced field images for the four target classes; keep a separate field test set untouched during training and model selection.
