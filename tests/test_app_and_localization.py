import io
import json
import warnings
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
import torch.nn as nn
from PIL import Image
from starlette.testclient import TestClient

from backend import app as app_module
from backend.inference import (
    PlantDocModel,
    _extract_cam_boxes,
    _map_crop_box_to_original,
    model as default_model,
)
from frontend.components import page, result_section
from scripts.export_onnx_with_cam import ExportableTomatoONNX, export_wrapper_to_onnx


def _make_jpeg_bytes(width: int, height: int, color=(80, 140, 60)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="JPEG")
    return buf.getvalue()


class _FakeORTSession:
    """Minimal dual-output InferenceSession stub matching ONNX Runtime's interface."""

    def __init__(self, probs: np.ndarray, cams: np.ndarray):
        self._probs = probs
        self._cams = cams

    def get_inputs(self):
        return [SimpleNamespace(name="image", shape=["batch", 256, 256, 3], type="tensor(float)")]

    def get_outputs(self):
        return [
            SimpleNamespace(name="probabilities", shape=["batch", 4]),
            SimpleNamespace(name="grad_cam", shape=["batch", 4, 8, 8]),
        ]

    def run(self, output_names, feed_dict):
        batch_size = next(iter(feed_dict.values())).shape[0]
        p = np.repeat(self._probs[None, :], batch_size, axis=0).astype(np.float32)
        c = np.repeat(self._cams[None, ...], batch_size, axis=0).astype(np.float32)
        if output_names is None or len(output_names) == 2:
            return [p, c]
        return [p]


def _make_dual_onnx_model(tmp_path: Path, probs: np.ndarray, cams: np.ndarray, monkeypatch) -> PlantDocModel:
    import onnxruntime as ort

    model_file = tmp_path / "model.onnx"
    model_file.write_bytes(b"stub-onnx")
    labels_file = tmp_path / "labels.json"
    labels_file.write_text(
        json.dumps(
            {
                "classes": ["early", "healthy", "late", "mold"],
                "web_keys": ["early", "healthy", "late", "mold"],
                "model_format": "onnx",
                "input_size": [256, 256],
                "input_layout": "NHWC",
                "resize_mode": "short_side_center_crop",
                "crop_pct": 0.875,
                "output_type": "probabilities",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(ort, "InferenceSession", lambda *args, **kwargs: _FakeORTSession(probs, cams))
    return PlantDocModel(model_path=model_file, labels_path=labels_file, model_format="onnx")


def test_cam_box_extraction_and_inverse_crop_mapping():
    cam = np.zeros((8, 8), dtype=np.float32)
    cam[2:5, 3:6] = 1.0  # concentrated hotspot near center
    boxes = _extract_cam_boxes(cam, 256, 256)
    assert len(boxes) == 1
    b = boxes[0]
    assert 60.0 <= b["u0"] < b["u1"] <= 220.0
    assert 40.0 <= b["v0"] < b["v1"] <= 190.0

    # Landscape 1600x800 photo: short side 800 -> resized 586x293, crop left=(586-256)//2=165, top=18
    crop_meta = {
        "mode": "short_side_center_crop",
        "orig_w": 1600,
        "orig_h": 800,
        "resized_w": 586,
        "resized_h": 293,
        "left": 165,
        "top": 18,
        "crop_w": 256,
        "crop_h": 256,
    }
    x1, y1, x2, y2 = _map_crop_box_to_original(b, crop_meta)
    # Center of crop must map near center of original 1600x800 image
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    assert 650.0 <= cx <= 1050.0
    assert 200.0 <= cy <= 550.0


def test_dual_output_disease_box_and_healthy_suppression(tmp_path: Path, monkeypatch):
    cams = np.zeros((4, 8, 8), dtype=np.float32)
    cams[0, 2:5, 2:5] = 1.0  # early blight focus
    cams[1, 1:6, 1:6] = 1.0  # healthy cam (should NOT produce disease box)

    # 1. Disease prediction ("early" at 84.5%)
    early_model = _make_dual_onnx_model(
        tmp_path, np.array([0.845, 0.055, 0.060, 0.040], dtype=np.float32), cams, monkeypatch
    )
    assert early_model.supports_localization is True

    img = Image.new("RGB", (900, 600), (60, 120, 50))
    res_early, err = early_model.predict_image(img, include_visuals=True)
    assert err is None
    assert res_early["top_key"] == "early"
    assert res_early["localization"]["supported"] is True
    assert len(res_early["localization"]["boxes"]) == 1
    box = res_early["localization"]["boxes"][0]
    assert box["label_key"] == "early"
    assert box["label_name"] == "Bercak kering"
    assert box["confidence"] == pytest.approx(84.5, abs=0.1)
    assert 0.0 <= box["norm_x1"] < box["norm_x2"] <= 1.0
    assert 0.0 <= box["norm_y1"] < box["norm_y2"] <= 1.0
    assert res_early["visuals"]["preview_data_url"].startswith("data:image/jpeg;base64,")
    assert res_early["visuals"]["heatmap_data_url"].startswith("data:image/png;base64,")

    # 2. Healthy prediction -> boxes must be empty
    healthy_model = _make_dual_onnx_model(
        tmp_path, np.array([0.03, 0.94, 0.01, 0.02], dtype=np.float32), cams, monkeypatch
    )
    res_healthy, _ = healthy_model.predict_image(img, include_visuals=True)
    assert res_healthy["top_key"] == "healthy"
    assert res_healthy["localization"]["boxes"] == []
    assert res_healthy["visuals"]["heatmap_data_url"] is None


def test_web_routes_render_box_label_and_fallback(tmp_path: Path, monkeypatch):
    # First verify default baseline model (single-output .tflite) still works cleanly
    client = TestClient(app_module.app)
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert "supports_localization" in health_resp.json()

    jpeg_bytes = _make_jpeg_bytes(400, 300)
    resp_default = client.post("/predict", files={"file": ("leaf.jpg", jpeg_bytes, "image/jpeg")})
    assert resp_default.status_code == 200
    assert "localization" in resp_default.json()["result"]

    # Now verify dual-output UI rendering via /analyze
    cams = np.zeros((4, 8, 8), dtype=np.float32)
    cams[2, 3:6, 4:7] = 1.0  # late blight hotspot
    dual_model = _make_dual_onnx_model(
        tmp_path, np.array([0.04, 0.02, 0.912, 0.028], dtype=np.float32), cams, monkeypatch
    )
    monkeypatch.setattr(app_module, "model", dual_model)

    analyze_resp = client.post("/analyze", files={"file": ("tomato.jpg", jpeg_bytes, "image/jpeg")})
    assert analyze_resp.status_code == 200
    html = analyze_resp.text
    assert "focus-box is-disease" in html
    assert "Busuk daun · 91.2%" in html
    assert "Tampilkan peta panas (Grad-CAM)" in html
    assert "Unduh gambar beranotasi" in html
    assert "data-boxes=" in html

    # Check edge-anchored label classes (top-right box -> is-inside & is-right) + uncertain state
    cams_edge = np.zeros((4, 8, 8), dtype=np.float32)
    cams_edge[3, 0:2, 6:8] = 1.0  # mold at top-right corner
    uncertain_model = _make_dual_onnx_model(
        tmp_path, np.array([0.15, 0.15, 0.22, 0.48], dtype=np.float32), cams_edge, monkeypatch
    )
    monkeypatch.setattr(app_module, "model", uncertain_model)
    uncertain_resp = client.post("/analyze", files={"file": ("tomato_edge.jpg", jpeg_bytes, "image/jpeg")})
    assert uncertain_resp.status_code == 200
    assert "focus-box is-uncertain" in uncertain_resp.text
    assert "focus-box-label is-inside is-right" in uncertain_resp.text
    assert "Jamur daun · 48.0%" in uncertain_resp.text

    # Check healthy HTML renders badge without disease bounding box
    healthy_model = _make_dual_onnx_model(
        tmp_path, np.array([0.02, 0.95, 0.02, 0.01], dtype=np.float32), cams_edge, monkeypatch
    )
    monkeypatch.setattr(app_module, "model", healthy_model)
    healthy_resp = client.post("/analyze", files={"file": ("healthy.jpg", jpeg_bytes, "image/jpeg")})
    assert healthy_resp.status_code == 200
    assert "healthy-photo-badge" in healthy_resp.text
    assert 'class="focus-box' not in healthy_resp.text
    assert "Daun sehat · 95.0%" in healthy_resp.text

    # Check /predict keeps lean JSON without visuals base64 bloat
    monkeypatch.setattr(app_module, "model", dual_model)
    predict_resp = client.post("/predict", files={"file": ("tomato.jpg", jpeg_bytes, "image/jpeg")})
    assert predict_resp.status_code == 200
    body = predict_resp.json()["result"]
    assert "visuals" not in body
    assert body["localization"]["boxes"][0]["label_name"] == "Busuk daun"
    assert body["localization"]["boxes"][0]["confidence"] == pytest.approx(91.2, abs=0.1)


def test_forward_only_gradcam_math_matches_autograd():
    class TinyConvNeXtHead(nn.Module):
        def __init__(self):
            super().__init__()
            self.norm = nn.LayerNorm(32, eps=1e-6)
            self.fc = nn.Linear(32, 4)

        def forward(self, feat):
            return self.fc(self.norm(feat.mean(dim=(2, 3))))

    class TinyBackbone(nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = nn.Conv2d(3, 32, kernel_size=3, stride=32, padding=1)
            self.head = TinyConvNeXtHead()

        def forward_features(self, x):
            return self.conv(x)

        def forward_head(self, feat):
            return self.head(feat)

    torch.manual_seed(7)
    backbone = TinyBackbone().eval()
    x_nhwc = torch.randint(0, 256, (1, 256, 256, 3), dtype=torch.float32)

    mean_tuple = (0.485, 0.456, 0.406)
    std_tuple = (0.229, 0.224, 0.225)
    temp = 1.786
    wrapper = ExportableTomatoONNX(backbone, mean_tuple, std_tuple, temp).eval()

    mean = torch.tensor(mean_tuple).view(1, 3, 1, 1)
    std = torch.tensor(std_tuple).view(1, 3, 1, 1)
    x_in = (x_nhwc.permute(0, 3, 1, 2) / 255.0 - mean) / std
    feat = backbone.forward_features(x_in)
    feat.retain_grad()
    logits = backbone.forward_head(feat)
    expected_probs = torch.softmax(logits.detach() / temp, dim=-1)

    autograd_cams = []
    for c in range(4):
        backbone.zero_grad(set_to_none=True)
        if feat.grad is not None:
            feat.grad.zero_()
        logits[0, c].backward(retain_graph=True)
        w = feat.grad[0].mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((w * feat[0]).sum(dim=0))
        cam = cam / cam.max().clamp_min(1e-8)
        autograd_cams.append(cam.detach())
    autograd_cams = torch.stack(autograd_cams)

    with torch.no_grad():
        actual_probs, actual_cams = wrapper(x_nhwc)

    assert torch.allclose(expected_probs, actual_probs, atol=1e-6, rtol=1e-6)
    assert torch.allclose(autograd_cams, actual_cams[0], atol=1e-5, rtol=1e-5)

    # Also test 384x384 + 2-view horizontal-flip TTA (12x12 spatial CAM grid)
    x_384 = torch.randint(0, 256, (1, 384, 384, 3), dtype=torch.float32)
    wrapper_tta = ExportableTomatoONNX(backbone, mean_tuple, std_tuple, temp, use_hflip_tta=True).eval()
    wrapper_single = ExportableTomatoONNX(backbone, mean_tuple, std_tuple, temp, use_hflip_tta=False).eval()
    with torch.no_grad():
        probs_tta, cams_tta = wrapper_tta(x_384)
        p_orig, c_orig = wrapper_single(x_384)
        p_flip, c_flip = wrapper_single(torch.flip(x_384, dims=[2]))  # NHWC width axis is 2

    assert cams_tta.shape == (1, 4, 12, 12)
    assert probs_tta.shape == (1, 4)
    # TTA probs must match softmax of averaged logits (using wrapper_single logits via log)
    logits_orig = torch.log(p_orig.clamp_min(1e-12)) * temp
    logits_flip = torch.log(p_flip.clamp_min(1e-12)) * temp
    expected_tta_probs = torch.softmax(0.5 * (logits_orig + logits_flip) / temp, dim=-1)
    assert torch.allclose(probs_tta, expected_tta_probs, atol=1e-5, rtol=1e-5)

    expected_tta_cam = 0.5 * (c_orig + torch.flip(c_flip, dims=[3]))
    expected_tta_cam = expected_tta_cam / expected_tta_cam.amax(dim=(2, 3), keepdim=True).clamp_min(1e-8)
    assert torch.allclose(cams_tta, expected_tta_cam, atol=1e-5, rtol=1e-5)


def test_384_crop_pct_1_localization(tmp_path: Path, monkeypatch):
    import onnxruntime as ort

    cams = np.zeros((4, 12, 12), dtype=np.float32)
    cams[0, 3:7, 4:8] = 1.0

    class _Stub384:
        def get_inputs(self):
            return [SimpleNamespace(name="image", shape=["batch", 384, 384, 3], type="tensor(float)")]

        def get_outputs(self):
            return [
                SimpleNamespace(name="probabilities", shape=["batch", 4]),
                SimpleNamespace(name="grad_cam", shape=["batch", 4, 12, 12]),
            ]

        def run(self, output_names, feed_dict):
            p = np.array([[0.89, 0.04, 0.05, 0.02]], dtype=np.float32)
            c = cams[None, ...]
            return [p, c] if len(output_names) == 2 else [p]

    model_file = tmp_path / "model.onnx"
    model_file.write_bytes(b"stub-384")
    labels_file = tmp_path / "labels.json"
    labels_file.write_text(
        json.dumps(
            {
                "classes": ["early", "healthy", "late", "mold"],
                "web_keys": ["early", "healthy", "late", "mold"],
                "model_format": "onnx",
                "input_size": [384, 384],
                "input_layout": "NHWC",
                "resize_mode": "short_side_center_crop",
                "crop_pct": 1.0,
                "output_type": "probabilities",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(ort, "InferenceSession", lambda *a, **k: _Stub384())
    m = PlantDocModel(model_path=model_file, labels_path=labels_file, model_format="onnx")
    res, err = m.predict_image(Image.new("RGB", (768, 1152), (50, 100, 40)), include_visuals=True)
    assert err is None
    assert len(res["localization"]["boxes"]) == 1
    assert res["localization"]["boxes"][0]["confidence"] == pytest.approx(89.0, abs=0.1)


def test_export_wrapper_to_onnx_uses_dynamo_and_suppresses_legacy_warning(tmp_path: Path, monkeypatch):
    calls = []

    def fake_dynamo_export(model, args, f, **kwargs):
        calls.append((args[0].shape, kwargs))
        warnings.warn(
            "`isinstance(treespec, LeafSpec)` is deprecated, use `isinstance(treespec, TreeSpec) and treespec.is_leaf()` instead.",
            FutureWarning,
        )
        warnings.warn("simulated pending deprecation", PendingDeprecationWarning)

    monkeypatch.setattr(torch.onnx, "export", fake_dynamo_export)
    dummy_model = nn.Identity()
    with warnings.catch_warnings(record=True) as recorded:
        warnings.simplefilter("always")
        export_wrapper_to_onnx(dummy_model, tmp_path / "model.onnx", img_size=384)

    assert len(calls) == 1
    input_shape, kwargs = calls[0]
    assert tuple(input_shape) == (2, 384, 384, 3)
    assert kwargs["dynamo"] is True
    assert kwargs["external_data"] is False
    assert kwargs["opset_version"] == 18
    assert isinstance(kwargs["dynamic_shapes"][0][0], torch.export.Dim)
    assert not any(
        issubclass(w.category, (DeprecationWarning, FutureWarning, PendingDeprecationWarning))
        for w in recorded
    )

    # Verify fallback suppresses the legacy TorchScript DeprecationWarning when dynamo export raises
    fallback_calls = []

    def fake_fallback_export(model, args, f, **kwargs):
        fallback_calls.append(kwargs.get("dynamo"))
        if kwargs.get("dynamo") is True:
            raise RuntimeError("simulated dynamo failure")
        warnings.warn(
            "You are using the legacy TorchScript-based ONNX export.",
            DeprecationWarning,
        )

    monkeypatch.setattr(torch.onnx, "export", fake_fallback_export)
    with warnings.catch_warnings(record=True) as recorded_fallback:
        warnings.simplefilter("always")
        export_wrapper_to_onnx(dummy_model, tmp_path / "fallback.onnx", img_size=384)

    assert fallback_calls == [True, False]
    assert not any(
        issubclass(w.category, (DeprecationWarning, FutureWarning, PendingDeprecationWarning))
        for w in recorded_fallback
    )


def test_comparison_page_renders_fasthtml_svg_charts():
    client = TestClient(app_module.app)

    home_resp = client.get("/")
    assert home_resp.status_code == 200
    assert 'href="/perbandingan"' in home_resp.text

    comp_resp = client.get("/perbandingan")
    assert comp_resp.status_code == 200
    html = comp_resp.text
    assert "<svg" in html
    assert html.count('class="svg-chart') >= 5
    assert "Perbandingan Model Lama vs Baru" in html
    assert "87.9%" in html
    assert "67.1%" in html
    assert "Kekurangan Model Baru &amp; Rekomendasi Peningkatan" in html or "Kekurangan Model Baru & Rekomendasi Peningkatan" in html
