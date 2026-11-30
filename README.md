# PlantDoc AI

Four-class tomato leaf classifier built with FastHTML and local ONNX Runtime / LiteRT inference. The interface is composed from Python FastTags and server-rendered routes; the project does not define separate HTML, CSS, or JavaScript frontend files. The stylesheet is embedded in Python, so the web interface loads without CDN assets.

## Structure

- `main.py` - localhost entry point
- `backend/` - FastHTML routes, configuration, and ONNX Runtime / LiteRT inference
- `frontend/` - Python UI components and offline stylesheet
- `plantdoc/` - local four-class model (`model.onnx` or `model.tflite`, plus `labels.json`); model files are not committed
- `notebooks/remake_convnext_field_4kelas.ipynb` - Option 2 Colab training notebook (`ConvNeXt-Tiny` ImageNet-22k + field datasets + PlantVillage copy-paste -> `model.onnx`)
- `notebooks/rencana_fine_tuning_tanpa_unknown.ipynb` - baseline MobileNetV2 Colab training notebook
- `notebooks/evaluasi_eksternal_plantcity_4kelas.ipynb` - external PlantCity evaluation notebook (supports `.onnx` and `.tflite`)
- `docs/` - project documentation and presentation sources
- `slides/` - rendered presentation assets

## Run locally

Use Python 3.12 or 3.13 for the local FastHTML application. Run the training notebooks in Google Colab with a T4 GPU.

Install dependencies into a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Open `http://127.0.0.1:5000`.

## Model

The app loads from `plantdoc/` by default and prefers `model.onnx` (via `onnxruntime`) when present, falling back to `model.tflite` (via `ai-edge-litert`). To select a different local directory or force a format, set `PLANTDOC_MODEL_DIR` and/or `PLANTDOC_MODEL_FORMAT` (`auto`, `onnx`, or `tflite`) before starting the app.

For Kaggle downloads inside Colab, keep `KAGGLE_API_TOKEN` in a local gitignored `key.env` (never committed or pushed) or in Colab Secrets with Notebook access enabled.

The model predicts one of four conditions: healthy, early blight, late blight, or leaf mold. It does not have an out-of-scope class, so images from another disease or non-tomato plants may still receive one of these labels. Low scores are marked as uncertain.

## Dataset choice and limitations

The MobileNetV2 baseline (`notebooks/rencana_fine_tuning_tanpa_unknown.ipynb`) trained solely on `manoela/plantvillage` achieved 96.2% on PlantVillage held-out test images but only 29.6% (28.6% with PIL bilinear resize) on 1,458 external `PlantCity` field photos. The Option 2 remake (`notebooks/remake_convnext_field_4kelas.ipynb`) upgrades the backbone to `convnext_tiny.fb_in22k_ft_in1k`, incorporates independent in-the-wild training sources (`uqtwei2/PlantWild` and `PlantDoc` `TRAIN` bounding-box crops), applies foreground segmentation + natural background copy-paste to PlantVillage leaves, enforces SHA-256 and perceptual dHash deduplication, and keeps `PlantCity` strictly untouched for final external evaluation.
