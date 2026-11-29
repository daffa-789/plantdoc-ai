import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
configured_model_dir = os.environ.get("PLANTDOC_MODEL_DIR")
ARTIFACTS_DIR = (
    Path(configured_model_dir).expanduser()
    if configured_model_dir
    else ROOT / "artifacts" / "models"
)
if not ARTIFACTS_DIR.is_absolute():
    ARTIFACTS_DIR = ROOT / ARTIFACTS_DIR
TFLITE_PATH = ARTIFACTS_DIR / "model.tflite"
LABELS_PATH = ARTIFACTS_DIR / "labels.json"
CONFIDENCE_THRESHOLD = 0.62
HOST = "127.0.0.1"
PORT = 5000
