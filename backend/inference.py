import json
import threading
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

from backend.config import (
    CONFIDENCE_THRESHOLD,
    LABELS_PATH,
    MODEL_FORMAT,
    ONNX_PATH,
    TFLITE_PATH,
)

CLASS_NAMES = {
    "healthy": "Tomato — Healthy",
    "early": "Tomato — Early Blight",
    "late": "Tomato — Late Blight",
    "mold": "Tomato — Leaf Mold",
    "unknown": "Unknown — Di luar empat kelas target",
}


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


class PlantDocModel:
    """Unified local classifier supporting ONNX Runtime (.onnx) and LiteRT (.tflite)."""

    def __init__(
        self,
        model_path=None,
        labels_path=LABELS_PATH,
        model_format=MODEL_FORMAT,
    ):
        self.labels_path = Path(labels_path)
        self.labels = json.loads(self.labels_path.read_text(encoding="utf-8"))
        self.web_keys = self.labels["web_keys"]
        self.resize_mode = self.labels.get("resize_mode", "squash")
        self.crop_pct = float(self.labels.get("crop_pct", 0.875))
        self.output_type = self.labels.get("output_type", "probabilities")
        self.inference_lock = threading.Lock()
        self.supports_unknown = "unknown" in self.web_keys

        self.model_path, self.model_format = self._resolve_model(model_path, model_format)
        if self.model_format == "onnx":
            self._init_onnx()
        elif self.model_format == "tflite":
            self._init_tflite()
        else:
            raise ValueError(f"Format model tidak didukung: {self.model_format}")

    def _resolve_model(self, model_path, model_format: str) -> tuple[Path, str]:
        fmt = (model_format or "auto").strip().lower()
        if model_path is not None:
            resolved = Path(model_path)
            if fmt == "auto":
                suffix = resolved.suffix.lower()
                if suffix == ".onnx":
                    fmt = "onnx"
                elif suffix == ".tflite":
                    fmt = "tflite"
                else:
                    raise ValueError(f"Ekstensi model tidak dikenali: {resolved.name}")
            return resolved, fmt

        model_dir = self.labels_path.parent
        onnx_candidate = model_dir / "model.onnx" if model_dir != ONNX_PATH.parent else ONNX_PATH
        tflite_candidate = model_dir / "model.tflite" if model_dir != TFLITE_PATH.parent else TFLITE_PATH

        if fmt == "onnx":
            if not onnx_candidate.is_file():
                raise FileNotFoundError(f"Model ONNX tidak ditemukan: {onnx_candidate}")
            return onnx_candidate, "onnx"
        if fmt == "tflite":
            if not tflite_candidate.is_file():
                raise FileNotFoundError(f"Model TFLite tidak ditemukan: {tflite_candidate}")
            return tflite_candidate, "tflite"
        if fmt != "auto":
            raise ValueError(f"PLANTDOC_MODEL_FORMAT tidak dikenal: {fmt}")

        if onnx_candidate.is_file():
            return onnx_candidate, "onnx"
        if tflite_candidate.is_file():
            return tflite_candidate, "tflite"
        raise FileNotFoundError(
            f"Tidak menemukan model.onnx maupun model.tflite di {model_dir}"
        )

    def _init_onnx(self):
        import onnxruntime as ort

        self.runtime_name = "onnxruntime"
        self.session = ort.InferenceSession(
            str(self.model_path), providers=["CPUExecutionProvider"]
        )
        inputs = self.session.get_inputs()
        outputs = self.session.get_outputs()
        if len(inputs) != 1 or len(outputs) != 1:
            raise ValueError("Model ONNX harus memiliki satu input dan satu output")
        self.input_name = inputs[0].name
        raw_in = list(inputs[0].shape)
        raw_out = list(outputs[0].shape)
        if len(raw_in) != 4 or len(raw_out) != 2:
            raise ValueError(f"Bentuk tensor ONNX tidak didukung: {raw_in} -> {raw_out}")
        self.input_shape = [1 if not isinstance(d, int) else d for d in raw_in]
        self.output_shape = [1 if not isinstance(d, int) else d for d in raw_out]
        if self.output_shape[1] != len(self.web_keys):
            raise ValueError("Jumlah kelas labels.json tidak sesuai dengan output model ONNX")
        if "float" not in inputs[0].type:
            raise ValueError(f"Model ONNX harus bertipe float32, bukan {inputs[0].type}")

        default_layout = (
            "NCHW"
            if self.input_shape[1] == 3 and self.input_shape[3] != 3
            else "NHWC"
        )
        self.input_layout = self.labels.get("input_layout", default_layout)
        if self.input_layout == "NHWC":
            self.input_height, self.input_width = self.input_shape[1], self.input_shape[2]
        elif self.input_layout == "NCHW":
            self.input_height, self.input_width = self.input_shape[2], self.input_shape[3]
        else:
            raise ValueError(f"Layout input tidak didukung: {self.input_layout}")

    def _init_tflite(self):
        from ai_edge_litert.interpreter import Interpreter

        self.runtime_name = "ai-edge-litert"
        self.interpreter = Interpreter(model_path=str(self.model_path))
        self.interpreter.allocate_tensors()
        input_details = self.interpreter.get_input_details()
        output_details = self.interpreter.get_output_details()
        if len(input_details) != 1 or len(output_details) != 1:
            raise ValueError("Model harus memiliki satu input dan satu output")
        self.input_index = input_details[0]["index"]
        self.output_index = output_details[0]["index"]
        self.input_shape = input_details[0]["shape"].tolist()
        self.output_shape = output_details[0]["shape"].tolist()
        if len(self.input_shape) != 4 or self.input_shape[0] != 1:
            raise ValueError(f"Bentuk input model tidak didukung: {self.input_shape}")
        if len(self.output_shape) != 2 or self.output_shape[1] != len(self.web_keys):
            raise ValueError("Jumlah kelas labels.json tidak sesuai dengan output model")
        if input_details[0]["dtype"] != np.float32:
            raise ValueError("Model PlantDoc harus menggunakan input float32")
        self.input_layout = "NHWC"
        self.input_height = self.input_shape[1]
        self.input_width = self.input_shape[2]

    def _prepare_pixels(self, image: Image.Image) -> np.ndarray:
        rgb = image.convert("RGB")
        if self.resize_mode == "short_side_center_crop":
            w, h = rgb.size
            short_target = max(self.input_width, self.input_height)
            short_side = int(round(short_target / self.crop_pct))
            if w < h:
                nw, nh = short_side, int(round(h * short_side / w))
            else:
                nh, nw = short_side, int(round(w * short_side / h))
            rgb = rgb.resize((nw, nh), Image.Resampling.BILINEAR)
            left = (nw - self.input_width) // 2
            top = (nh - self.input_height) // 2
            rgb = rgb.crop((left, top, left + self.input_width, top + self.input_height))
        else:
            rgb = rgb.resize((self.input_width, self.input_height), Image.Resampling.BILINEAR)

        pixels = np.asarray(rgb, dtype=np.float32)
        if self.input_layout == "NCHW":
            pixels = np.transpose(pixels, (2, 0, 1))
        return np.expand_dims(pixels, axis=0)

    def _invoke(self, batch: np.ndarray) -> np.ndarray:
        with self.inference_lock:
            if self.model_format == "onnx":
                scores = self.session.run(None, {self.input_name: batch})[0][0]
            else:
                self.interpreter.set_tensor(self.input_index, batch)
                self.interpreter.invoke()
                scores = self.interpreter.get_tensor(self.output_index)[0]
        scores = np.asarray(scores, dtype=np.float32)
        if self.output_type == "logits" or np.any(scores < 0.0) or not np.isclose(scores.sum(), 1.0, atol=1e-2):
            scores = _softmax(scores)
        return scores

    def metadata(self):
        return {
            "model": self.model_path.name,
            "format": self.model_format,
            "runtime": self.runtime_name,
            "classes": self.web_keys,
            "input_shape": self.input_shape,
            "input_layout": self.input_layout,
            "output_shape": self.output_shape,
            "resize_mode": self.resize_mode,
            "confidence_threshold": CONFIDENCE_THRESHOLD,
            "supports_unknown": self.supports_unknown,
            "rejection_mode": "learned_unknown" if self.supports_unknown else "confidence_only",
        }

    def predict_image(self, image: Image.Image) -> tuple[dict | None, dict | None]:
        batch = self._prepare_pixels(image)
        probabilities = self._invoke(batch)

        predictions = {
            key: float(probability)
            for key, probability in zip(self.web_keys, probabilities)
        }
        top_index = int(np.argmax(probabilities))
        top_key = self.web_keys[top_index]
        confidence = float(probabilities[top_index])
        rejected = top_key == "unknown"
        return {
            "top_key": top_key,
            "top_name": CLASS_NAMES.get(top_key, top_key),
            "confidence": confidence * 100,
            "uncertain": not rejected and confidence < CONFIDENCE_THRESHOLD,
            "rejected": rejected,
            "rejection_code": "UNKNOWN_INPUT" if rejected else None,
            "status": "rejected" if rejected else "prediction",
            "predictions": predictions,
        }, None


def read_image(image_bytes: bytes) -> Image.Image:
    with Image.open(BytesIO(image_bytes)) as image:
        return image.convert("RGB")


model = PlantDocModel()
