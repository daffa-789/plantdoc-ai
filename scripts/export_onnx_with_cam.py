"""Re-export an already-trained ConvNeXt-Tiny checkpoint (`best.pt`) to dual-output ONNX (`probabilities`, `grad_cam`).

Usage example (on Kaggle/Colab or local machine with `timm`, `onnx`, `onnxscript`, `onnxruntime` installed):
    python scripts/export_onnx_with_cam.py --artifact-dir /kaggle/working/plantdoc_remake
"""

from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn


CLASS_NAMES = ["early", "healthy", "late", "mold"]
DEFAULT_BACKBONE = "convnext_tiny.fb_in22k_ft_in1k"
DEFAULT_IMG_SIZE = 256
DEFAULT_CROP_PCT = 0.875


class ExportableTomatoONNX(nn.Module):
    """Wrap a ConvNeXt classifier with NHWC preprocessing, temperature scaling, optional HFlip TTA, and forward-only Grad-CAM."""

    def __init__(
        self,
        backbone_net: nn.Module,
        mean: tuple[float, ...],
        std: tuple[float, ...],
        temp: float,
        use_hflip_tta: bool = False,
    ):
        super().__init__()
        self.backbone = backbone_net
        self.register_buffer("mean", torch.tensor(mean, dtype=torch.float32).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor(std, dtype=torch.float32).view(1, 3, 1, 1))
        self.temp = float(temp)
        self.use_hflip_tta = bool(use_hflip_tta)

        head_norm = backbone_net.head.norm
        head_fc = backbone_net.head.fc
        num_classes, num_features = head_fc.weight.shape[:2]
        norm_w = head_norm.weight.detach().reshape(1, num_features)
        fc_w = head_fc.weight.detach().reshape(num_classes, num_features)
        v = fc_w * norm_w
        self.register_buffer("cam_v", v)
        self.register_buffer("cam_v_mean", v.mean(dim=-1, keepdim=True))
        self.norm_eps = float(getattr(head_norm, "eps", 1e-6))
        self.num_features = float(num_features)

    def _forward_gradcam(self, feat: torch.Tensor) -> torch.Tensor:
        u = feat.mean(dim=(2, 3))
        mu = u.mean(dim=-1, keepdim=True)
        var = ((u - mu) ** 2).mean(dim=-1, keepdim=True)
        sigma = torch.sqrt(var + self.norm_eps)
        u_hat = (u - mu) / sigma
        v_uhat = torch.matmul(u_hat, self.cam_v.t()) / self.num_features
        grad_u = (
            self.cam_v.unsqueeze(0)
            - self.cam_v_mean.unsqueeze(0)
            - u_hat.unsqueeze(1) * v_uhat.unsqueeze(-1)
        ) / sigma.unsqueeze(-1)
        cam = torch.relu((grad_u.unsqueeze(-1).unsqueeze(-1) * feat.unsqueeze(1)).sum(dim=2))
        return cam / cam.amax(dim=(2, 3), keepdim=True).clamp_min(1e-8)

    def forward(self, x_nhwc_0_255: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = x_nhwc_0_255.permute(0, 3, 1, 2) / 255.0
        x = (x - self.mean) / self.std
        feat_a = self.backbone.forward_features(x)
        logits_a = self.backbone.forward_head(feat_a)
        cam_a = self._forward_gradcam(feat_a)

        if self.use_hflip_tta:
            x_flip = torch.flip(x, dims=[3])
            feat_b = self.backbone.forward_features(x_flip)
            logits_b = self.backbone.forward_head(feat_b)
            cam_b = torch.flip(self._forward_gradcam(feat_b), dims=[3])
            logits = 0.5 * (logits_a + logits_b)
            cam_mix = 0.5 * (cam_a + cam_b)
            grad_cam = cam_mix / cam_mix.amax(dim=(2, 3), keepdim=True).clamp_min(1e-8)
        else:
            logits = logits_a
            grad_cam = cam_a

        probs = torch.softmax(logits / self.temp, dim=-1)
        return probs, grad_cam


def export_wrapper_to_onnx(wrapper: nn.Module, onnx_path: Path, img_size: int) -> None:
    """Export wrapper to a single ONNX file using torch.export (dynamo=True) when available, with quiet legacy fallback."""
    exported_with_dynamo = False
    if hasattr(torch, "export") and hasattr(torch.export, "Dim"):
        # Use batch=2 in the example tensor so torch.export does not statically specialize batch to 1.
        dummy_dynamo = torch.zeros(2, img_size, img_size, 3, dtype=torch.float32)
        batch_dim = torch.export.Dim("batch", min=1)
        try:
            with warnings.catch_warnings():
                for _wcat in (DeprecationWarning, FutureWarning, PendingDeprecationWarning):
                    warnings.filterwarnings("ignore", category=_wcat)
                torch.onnx.export(
                    wrapper,
                    (dummy_dynamo,),
                    str(onnx_path),
                    dynamo=True,
                    external_data=False,
                    opset_version=18,
                    input_names=["image"],
                    output_names=["probabilities", "grad_cam"],
                    dynamic_shapes=({0: batch_dim},),
                )
            exported_with_dynamo = True
        except Exception as dynamo_err:
            print(f"Info: dynamo ONNX exporter dilewati ({dynamo_err}); beralih ke TorchScript exporter.")

    if not exported_with_dynamo:
        dummy_legacy = torch.zeros(1, img_size, img_size, 3, dtype=torch.float32)
        legacy_kwargs = dict(
            export_params=True,
            opset_version=17,
            do_constant_folding=True,
            input_names=["image"],
            output_names=["probabilities", "grad_cam"],
            dynamic_axes={
                "image": {0: "batch"},
                "probabilities": {0: "batch"},
                "grad_cam": {0: "batch"},
            },
        )
        with warnings.catch_warnings():
            for _wcat in (DeprecationWarning, FutureWarning, PendingDeprecationWarning):
                warnings.filterwarnings("ignore", category=_wcat)
            try:
                torch.onnx.export(wrapper, dummy_legacy, str(onnx_path), dynamo=False, **legacy_kwargs)
            except TypeError:
                torch.onnx.export(wrapper, dummy_legacy, str(onnx_path), **legacy_kwargs)


def export_dual_output(
    artifact_dir: Path,
    temperature_override: float | None = None,
    use_hflip_tta: bool | None = None,
) -> Path:
    import onnx
    import onnxruntime as ort
    import timm

    ckpt_path = artifact_dir / "best.pt"
    if not ckpt_path.is_file():
        raise FileNotFoundError(f"Checkpoint tidak ditemukan: {ckpt_path}")

    labels_path = artifact_dir / "labels.json"
    labels = json.loads(labels_path.read_text(encoding="utf-8")) if labels_path.is_file() else {}
    temp_path = artifact_dir / "temperature_scaling.json"
    temp_data = json.loads(temp_path.read_text(encoding="utf-8")) if temp_path.is_file() else {}

    backbone_name = labels.get("backbone", DEFAULT_BACKBONE)
    classes = labels.get("classes", CLASS_NAMES)
    input_size = labels.get("input_size", [DEFAULT_IMG_SIZE, DEFAULT_IMG_SIZE])
    img_size = int(input_size[0])
    crop_pct = float(labels.get("crop_pct", DEFAULT_CROP_PCT))
    hflip_tta = bool(labels.get("tta_hflip", False) if use_hflip_tta is None else use_hflip_tta)
    temperature = float(
        temperature_override
        if temperature_override is not None
        else labels.get("temperature", temp_data.get("temperature", 1.0))
    )

    backbone = timm.create_model(backbone_name, pretrained=False, num_classes=len(classes))
    backbone.load_state_dict(torch.load(ckpt_path, map_location="cpu", weights_only=True))
    backbone.eval()

    data_cfg = timm.data.resolve_model_data_config(backbone)
    mean = tuple(float(x) for x in data_cfg["mean"])
    std = tuple(float(x) for x in data_cfg["std"])

    wrapper = ExportableTomatoONNX(
        backbone, mean, std, temperature, use_hflip_tta=hflip_tta
    ).eval()
    onnx_path = artifact_dir / "model.onnx"
    export_wrapper_to_onnx(wrapper, onnx_path, img_size)

    data_sidecar = Path(str(onnx_path) + ".data")
    if data_sidecar.exists():
        onnx_model = onnx.load(str(onnx_path), load_external_data=True)
        onnx.save_model(onnx_model, str(onnx_path), save_as_external_data=False)
        data_sidecar.unlink()
    onnx.checker.check_model(str(onnx_path))

    # Parity check against PyTorch
    rng = np.random.default_rng(42)
    test_arr = rng.uniform(0.0, 255.0, size=(2, img_size, img_size, 3)).astype(np.float32)
    with torch.no_grad():
        pt_probs, pt_cams = wrapper(torch.from_numpy(test_arr))
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    ort_probs, ort_cams = session.run(None, {session.get_inputs()[0].name: test_arr})
    assert np.allclose(pt_probs.numpy(), ort_probs, atol=1e-4, rtol=1e-4)
    assert np.allclose(pt_cams.numpy(), ort_cams, atol=1e-4, rtol=1e-4)

    tta_note = " + 2-view hflip TTA" if hflip_tta else ""
    updated_labels = {
        "classes": classes,
        "web_keys": labels.get("web_keys", classes),
        "model_format": "onnx",
        "backbone": backbone_name,
        "input_size": [img_size, img_size],
        "input_layout": "NHWC",
        "resize_mode": labels.get("resize_mode", "short_side_center_crop"),
        "crop_pct": crop_pct,
        "output_type": "probabilities",
        "output_names": ["probabilities", "grad_cam"],
        "preprocessing": f"tersemat di model.onnx (NHWC float32 0..255 -> mean/std{tta_note} + temperature + softmax)",
        "temperature": temperature,
        "tta_hflip": hflip_tta,
        "localization": {
            "method": "grad_cam",
            "runtime": "onnx_dual_output",
            "ground_truth_boxes": False,
        },
    }
    labels_path.write_text(json.dumps(updated_labels, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Ekspor dual-output selesai: {onnx_path} ({onnx_path.stat().st_size / 1024 / 1024:.2f} MB)")
    return onnx_path


def main():
    parser = argparse.ArgumentParser(description="Re-export best.pt ke dual-output model.onnx (probabilities + grad_cam)")
    parser.add_argument("--artifact-dir", type=Path, required=True, help="Folder berisi best.pt dan labels.json")
    parser.add_argument("--temperature", type=float, default=None, help="Override nilai temperature scaling (opsional)")
    parser.add_argument("--tta", action="store_true", help="Aktifkan 2-view horizontal-flip TTA di dalam model.onnx")
    args = parser.parse_args()
    export_dual_output(args.artifact_dir, args.temperature, True if args.tta else None)


if __name__ == "__main__":
    main()
