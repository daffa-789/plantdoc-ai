import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
configured_model_dir = os.environ.get("PLANTDOC_MODEL_DIR")
ARTIFACTS_DIR = (
    Path(configured_model_dir).expanduser()
    if configured_model_dir
    else ROOT / "plantdoc"
)
if not ARTIFACTS_DIR.is_absolute():
    ARTIFACTS_DIR = ROOT / ARTIFACTS_DIR
ONNX_PATH = ARTIFACTS_DIR / "model.onnx"
TFLITE_PATH = ARTIFACTS_DIR / "model.tflite"
LABELS_PATH = ARTIFACTS_DIR / "labels.json"
MODEL_FORMAT = os.environ.get("PLANTDOC_MODEL_FORMAT", "auto").strip().lower()
CONFIDENCE_THRESHOLD = 0.62
HOST = "127.0.0.1"
PORT = 5000
