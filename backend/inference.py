import base64
from collections import deque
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

LOCALIZATION_SHORT_NAMES = {
    "healthy": "Daun sehat",
    "early": "Bercak kering",
    "late": "Busuk daun",
    "mold": "Jamur daun",
    "unknown": "Di luar cakupan",
}

MIN_BOX_CONFIDENCE = 0.35
CAM_GRID_SIZE = 64
CAM_THRESHOLD = 0.52
CAM_FALLBACK_THRESHOLD = 0.42


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def _normalize_cam(cam: np.ndarray) -> np.ndarray:
    arr = np.maximum(np.asarray(cam, dtype=np.float32), 0.0)
    peak = float(arr.max())
    if peak <= 1e-8:
        return np.zeros_like(arr, dtype=np.float32)
    return arr / peak


def _extract_cam_boxes(cam_grid: np.ndarray, crop_w: int, crop_h: int) -> list[dict]:
    """Extract up to 2 primary focus boxes in crop coordinates from a normalized CAM grid."""
    cam_norm = _normalize_cam(cam_grid)
    if float(cam_norm.max()) <= 1e-6:
        return []

    upsampled = np.asarray(
        Image.fromarray(cam_norm, mode="F").resize(
            (CAM_GRID_SIZE, CAM_GRID_SIZE), Image.Resampling.BILINEAR
        ),
        dtype=np.float32,
    )
    upsampled = _normalize_cam(upsampled)

    def find_components(thresh: float) -> list[dict]:
        mask = upsampled >= thresh
        visited = np.zeros_like(mask, dtype=bool)
        components = []
        h, w = mask.shape
        min_pixels = max(4, int(round(0.012 * h * w)))
        for r in range(h):
            for c in range(w):
                if not mask[r, c] or visited[r, c]:
                    continue
                queue = deque([(r, c)])
                visited[r, c] = True
                pixels = []
                r_min = r_max = r
                c_min = c_max = c
                while queue:
                    cr, cc = queue.popleft()
                    pixels.append((cr, cc))
                    if cr < r_min:
                        r_min = cr
                    if cr > r_max:
                        r_max = cr
                    if cc < c_min:
                        c_min = cc
                    if cc > c_max:
                        c_max = cc
                    for dr in (-1, 0, 1):
                        for dc in (-1, 0, 1):
                            if dr == 0 and dc == 0:
                                continue
                            nr, nc = cr + dr, cc + dc
                            if 0 <= nr < h and 0 <= nc < w and mask[nr, nc] and not visited[nr, nc]:
                                visited[nr, nc] = True
                                queue.append((nr, nc))
                if len(pixels) < min_pixels:
                    continue
                peak_val = max(float(upsampled[pr, pc]) for pr, pc in pixels)
                if peak_val < 0.55:
                    continue
                area_frac = len(pixels) / float(h * w)
                components.append(
                    {
                        "x0": c_min / float(w),
                        "y0": r_min / float(h),
                        "x1": (c_max + 1) / float(w),
                        "y1": (r_max + 1) / float(h),
                        "peak": peak_val,
                        "area": area_frac,
                        "score": peak_val * float(np.sqrt(area_frac)),
                    }
                )
        components.sort(key=lambda item: item["score"], reverse=True)
        return components

    comps = find_components(CAM_THRESHOLD)
    if not comps:
        comps = find_components(CAM_FALLBACK_THRESHOLD)
    if not comps:
        return []

    selected = [comps[0]]
    for cand in comps[1:]:
        if cand["peak"] >= 0.72 and cand["area"] >= 0.025:
            selected.append(cand)
        if len(selected) >= 2:
            break

    pad_x = 0.035 * crop_w
    pad_y = 0.035 * crop_h
    boxes = []
    for comp in selected:
        u0 = max(0.0, comp["x0"] * crop_w - pad_x)
        v0 = max(0.0, comp["y0"] * crop_h - pad_y)
        u1 = min(float(crop_w), comp["x1"] * crop_w + pad_x)
        v1 = min(float(crop_h), comp["y1"] * crop_h + pad_y)
        boxes.append(
            {
                "u0": u0,
                "v0": v0,
                "u1": u1,
                "v1": v1,
                "peak_activation": round(comp["peak"], 4),
            }
        )
    return boxes


def _map_crop_box_to_original(box: dict, crop_meta: dict) -> tuple[float, float, float, float]:
    orig_w = float(crop_meta["orig_w"])
    orig_h = float(crop_meta["orig_h"])
    if crop_meta["mode"] == "short_side_center_crop":
        nw = float(crop_meta["resized_w"])
        nh = float(crop_meta["resized_h"])
        left = float(crop_meta["left"])
        top = float(crop_meta["top"])
        x1 = (box["u0"] + left) * orig_w / nw
        x2 = (box["u1"] + left) * orig_w / nw
        y1 = (box["v0"] + top) * orig_h / nh
        y2 = (box["v1"] + top) * orig_h / nh
    else:
        cw = float(crop_meta["crop_w"])
        ch = float(crop_meta["crop_h"])
        x1 = box["u0"] * orig_w / cw
        x2 = box["u1"] * orig_w / cw
        y1 = box["v0"] * orig_h / ch
        y2 = box["v1"] * orig_h / ch
    return (
        max(0.0, min(orig_w, x1)),
        max(0.0, min(orig_h, y1)),
        max(0.0, min(orig_w, x2)),
        max(0.0, min(orig_h, y2)),
    )


def _render_heatmap_data_url(
    cam_grid: np.ndarray, crop_meta: dict, view_w: int, view_h: int
) -> str:
    cam_norm = _normalize_cam(cam_grid)
    crop_w = int(crop_meta["crop_w"])
    crop_h = int(crop_meta["crop_h"])
    cam_crop = np.asarray(
        Image.fromarray(cam_norm, mode="F").resize((crop_w, crop_h), Image.Resampling.BILINEAR),
        dtype=np.float32,
    )
    if crop_meta["mode"] == "short_side_center_crop":
        nw = int(crop_meta["resized_w"])
        nh = int(crop_meta["resized_h"])
        left = int(crop_meta["left"])
        top = int(crop_meta["top"])
        canvas = np.zeros((nh, nw), dtype=np.float32)
        y_end = min(nh, top + crop_h)
        x_end = min(nw, left + crop_w)
        canvas[top:y_end, left:x_end] = cam_crop[: y_end - top, : x_end - left]
        cam_view = np.asarray(
            Image.fromarray(canvas, mode="F").resize((view_w, view_h), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )
    else:
        cam_view = np.asarray(
            Image.fromarray(cam_crop, mode="F").resize((view_w, view_h), Image.Resampling.BILINEAR),
            dtype=np.float32,
        )

    cam_view = np.clip(cam_view, 0.0, 1.0)
    intensity = np.clip((cam_view - 0.22) / 0.78, 0.0, 1.0)
    rgba = np.zeros((view_h, view_w, 4), dtype=np.uint8)
    rgba[..., 0] = np.clip(235 + 20 * intensity, 0, 255).astype(np.uint8)
    rgba[..., 1] = np.clip(185 * (1.0 - intensity) + 45 * intensity, 0, 255).astype(np.uint8)
    rgba[..., 2] = np.clip(35 * (1.0 - intensity), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(intensity * 190.0, 0, 190).astype(np.uint8)

    buf = BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _render_preview_data_url(image: Image.Image, max_dim: int = 880) -> tuple[str, int, int]:
    rgb = image.convert("RGB")
    w, h = rgb.size
    if max(w, h) > max_dim:
        scale = max_dim / float(max(w, h))
        rgb = rgb.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.BILINEAR,
        )
    vw, vh = rgb.size
    buf = BytesIO()
    rgb.save(buf, format="JPEG", quality=86)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii"), vw, vh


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
        self.supports_localization = False
        self.cam_output_name = None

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
        if len(inputs) != 1 or len(outputs) not in (1, 2):
            raise ValueError("Model ONNX harus memiliki satu input dan satu atau dua output")
        self.input_name = inputs[0].name
        self.prob_output_name = outputs[0].name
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

        if len(outputs) == 2:
            cam_shape = list(outputs[1].shape)
            if len(cam_shape) != 4 or (isinstance(cam_shape[1], int) and cam_shape[1] != len(self.web_keys)):
                raise ValueError(f"Bentuk tensor Grad-CAM ONNX tidak didukung: {cam_shape}")
            self.cam_output_name = outputs[1].name
            self.supports_localization = True
        else:
            self.cam_output_name = None
            self.supports_localization = False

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
        self.supports_localization = False
        self.cam_output_name = None

    def _prepare_pixels(self, image: Image.Image) -> tuple[np.ndarray, dict]:
        rgb = image.convert("RGB")
        orig_w, orig_h = rgb.size
        if self.resize_mode == "short_side_center_crop":
            short_target = max(self.input_width, self.input_height)
            short_side = int(round(short_target / self.crop_pct))
            if orig_w < orig_h:
                nw, nh = short_side, int(round(orig_h * short_side / orig_w))
            else:
                nh, nw = short_side, int(round(orig_w * short_side / orig_h))
            rgb = rgb.resize((nw, nh), Image.Resampling.BILINEAR)
            left = (nw - self.input_width) // 2
            top = (nh - self.input_height) // 2
            rgb = rgb.crop((left, top, left + self.input_width, top + self.input_height))
            crop_meta = {
                "mode": "short_side_center_crop",
                "orig_w": orig_w,
                "orig_h": orig_h,
                "resized_w": nw,
                "resized_h": nh,
                "left": left,
                "top": top,
                "crop_w": self.input_width,
                "crop_h": self.input_height,
            }
        else:
            rgb = rgb.resize((self.input_width, self.input_height), Image.Resampling.BILINEAR)
            crop_meta = {
                "mode": "squash",
                "orig_w": orig_w,
                "orig_h": orig_h,
                "crop_w": self.input_width,
                "crop_h": self.input_height,
            }

        pixels = np.asarray(rgb, dtype=np.float32)
        if self.input_layout == "NCHW":
            pixels = np.transpose(pixels, (2, 0, 1))
        return np.expand_dims(pixels, axis=0), crop_meta

    def _invoke(self, batch: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
        cams = None
        with self.inference_lock:
            if self.model_format == "onnx":
                output_names = [self.prob_output_name]
                if self.supports_localization and self.cam_output_name:
                    output_names.append(self.cam_output_name)
                outputs = self.session.run(output_names, {self.input_name: batch})
                scores = outputs[0][0]
                if len(outputs) == 2:
                    cams = np.asarray(outputs[1][0], dtype=np.float32)
            else:
                self.interpreter.set_tensor(self.input_index, batch)
                self.interpreter.invoke()
                scores = self.interpreter.get_tensor(self.output_index)[0]
        scores = np.asarray(scores, dtype=np.float32)
        if self.output_type == "logits" or np.any(scores < 0.0) or not np.isclose(scores.sum(), 1.0, atol=1e-2):
            scores = _softmax(scores)
        return scores, cams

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
            "supports_localization": self.supports_localization,
            "localization_method": "grad_cam_box" if self.supports_localization else None,
            "rejection_mode": "learned_unknown" if self.supports_unknown else "confidence_only",
        }

    def predict_image(
        self, image: Image.Image, include_visuals: bool = False
    ) -> tuple[dict | None, dict | None]:
        batch, crop_meta = self._prepare_pixels(image)
        probabilities, cams = self._invoke(batch)

        predictions = {
            key: float(probability)
            for key, probability in zip(self.web_keys, probabilities)
        }
        top_index = int(np.argmax(probabilities))
        top_key = self.web_keys[top_index]
        confidence = float(probabilities[top_index])
        rejected = top_key == "unknown"
        uncertain = not rejected and confidence < CONFIDENCE_THRESHOLD

        orig_w = int(crop_meta["orig_w"])
        orig_h = int(crop_meta["orig_h"])
        boxes = []
        top_cam = None
        if cams is not None and top_key not in ("healthy", "unknown") and confidence >= MIN_BOX_CONFIDENCE:
            top_cam = cams[top_index]
            raw_boxes = _extract_cam_boxes(top_cam, self.input_width, self.input_height)
            short_name = LOCALIZATION_SHORT_NAMES.get(top_key, top_key)
            for raw_box in raw_boxes:
                x1, y1, x2, y2 = _map_crop_box_to_original(raw_box, crop_meta)
                if x2 - x1 < 4.0 or y2 - y1 < 4.0:
                    continue
                boxes.append(
                    {
                        "label_key": top_key,
                        "label_name": short_name,
                        "confidence": round(confidence * 100.0, 1),
                        "uncertain": uncertain,
                        "peak_activation": raw_box["peak_activation"],
                        "x1": round(x1, 1),
                        "y1": round(y1, 1),
                        "x2": round(x2, 1),
                        "y2": round(y2, 1),
                        "norm_x1": round(x1 / orig_w, 4),
                        "norm_y1": round(y1 / orig_h, 4),
                        "norm_x2": round(x2 / orig_w, 4),
                        "norm_y2": round(y2 / orig_h, 4),
                    }
                )

        localization = {
            "supported": self.supports_localization,
            "method": "grad_cam_box" if self.supports_localization else None,
            "image_width": orig_w,
            "image_height": orig_h,
            "boxes": boxes,
        }

        result = {
            "top_key": top_key,
            "top_name": CLASS_NAMES.get(top_key, top_key),
            "confidence": confidence * 100,
            "uncertain": uncertain,
            "rejected": rejected,
            "rejection_code": "UNKNOWN_INPUT" if rejected else None,
            "status": "rejected" if rejected else "prediction",
            "predictions": predictions,
            "localization": localization,
        }

        if include_visuals:
            preview_url, view_w, view_h = _render_preview_data_url(image)
            heatmap_url = (
                _render_heatmap_data_url(top_cam, crop_meta, view_w, view_h)
                if top_cam is not None and boxes
                else None
            )
            result["visuals"] = {
                "preview_data_url": preview_url,
                "heatmap_data_url": heatmap_url,
                "view_width": view_w,
                "view_height": view_h,
            }

        return result, None


def read_image(image_bytes: bytes) -> Image.Image:
    with Image.open(BytesIO(image_bytes)) as image:
        return image.convert("RGB")


model = PlantDocModel()
