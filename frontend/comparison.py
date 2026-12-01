import csv
import json
from pathlib import Path
from fasthtml.common import Div, H1, H2, H3, Main, Meta, P, Section, Span, Strong, Svg, Table, Tbody, Td, Th, Thead, Title, Tr, ft_hx

from backend.config import ARTIFACTS_DIR


CLASS_ORDER = ("healthy", "early", "late", "mold")
CLASS_SHORT_LABELS = {
    "healthy": "Healthy",
    "early": "Early",
    "late": "Late",
    "mold": "Mold",
}

BENCHMARK_SUMMARY = {
    "domain_accuracy": [
        {"label": "PlantVillage (Lab)", "old": 96.2, "new": 97.4, "note": "n=817 lama / 542 baru"},
        {"label": "PlantDoc TEST", "old": 45.5, "new": 87.9, "note": "n=33 foto target"},
        {"label": "PlantCity (240)", "old": 29.6, "new": 67.1, "note": "60/kelas (lama 1.458: 28.6%)"},
        {"label": "Field Test Internal", "old": None, "new": 84.3, "note": "n=381 (khusus model baru)"},
    ],
    "plantdoc_per_class_recall": [
        {"label": "Healthy (n=8)", "old": 0.0, "new": 87.5},
        {"label": "Early (n=9)", "old": 88.9, "new": 100.0},
        {"label": "Late (n=10)", "old": 70.0, "new": 80.0},
        {"label": "Mold (n=6)", "old": 0.0, "new": 83.3},
    ],
    "plantcity_per_class_recall": [
        {"label": "Healthy (n=60)", "old": 0.0, "new": 96.7},
        {"label": "Early (n=60)", "old": 83.3, "new": 68.3},
        {"label": "Late (n=60)", "old": 35.0, "new": 46.7},
        {"label": "Mold (n=60)", "old": 0.0, "new": 56.7},
    ],
    "plantcity_cm_old": {
        "healthy": {"healthy": 0, "early": 32, "late": 28, "mold": 0},
        "early": {"healthy": 0, "early": 50, "late": 10, "mold": 0},
        "late": {"healthy": 0, "early": 39, "late": 21, "mold": 0},
        "mold": {"healthy": 0, "early": 51, "late": 9, "mold": 0},
    },
    "plantcity_cm_new": {
        "healthy": {"healthy": 58, "early": 1, "late": 0, "mold": 1},
        "early": {"healthy": 0, "early": 41, "late": 18, "mold": 1},
        "late": {"healthy": 0, "early": 32, "late": 28, "mold": 0},
        "mold": {"healthy": 0, "early": 24, "late": 2, "mold": 34},
    },
    "field_test_cm_default": {
        "healthy": {"healthy": 101, "early": 3, "late": 0, "mold": 6},
        "early": {"healthy": 0, "early": 67, "late": 6, "mold": 4},
        "late": {"healthy": 2, "early": 16, "late": 73, "mold": 3},
        "mold": {"healthy": 12, "early": 1, "late": 7, "mold": 80},
    },
}


def _svg_el(tag: str, *children, **attrs):
    """Build an SVG child element using ft_hx without colliding with pathlib.Path."""
    return ft_hx(tag, *children, **attrs)


def _load_live_artifacts(artifacts_dir: Path = ARTIFACTS_DIR) -> dict:
    """Read available evaluation, parity, and confusion-matrix artifacts from disk."""
    data: dict = {}
    eval_path = artifacts_dir / "evaluation.json"
    if eval_path.is_file():
        try:
            data["evaluation"] = json.loads(eval_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    parity_path = artifacts_dir / "onnx_parity.json"
    if parity_path.is_file():
        try:
            data["onnx_parity"] = json.loads(parity_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    cm_path = artifacts_dir / "confusion_matrix.csv"
    if cm_path.is_file():
        try:
            with cm_path.open(encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            parsed_cm = {}
            for row in rows:
                actual = row.get("actual")
                if actual in CLASS_ORDER:
                    parsed_cm[actual] = {c: int(row[c]) for c in CLASS_ORDER if c in row}
            if set(parsed_cm) == set(CLASS_ORDER):
                data["field_test_cm"] = parsed_cm
        except Exception:
            pass
    return data


def grouped_bar_chart_svg(
    categories: list[dict],
    aria_label: str,
    old_label: str = "Model lama (MobileNetV2 TFLite)",
    new_label: str = "Model baru (ConvNeXt-Small ONNX)",
):
    """Render a responsive grouped bar chart (0-100%) purely in FastHTML SVG."""
    width = 680
    height = 295
    pad_l, pad_r, pad_t, pad_b = 46, 18, 42, 62
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    n_groups = len(categories)
    slot_w = plot_w / max(1, n_groups)

    elements = []
    # Legend
    elements.extend(
        [
            _svg_el("rect", x=pad_l, y=10, width=12, height=12, rx=3, fill="#75857a"),
            _svg_el("text", old_label, x=pad_l + 18, y=20, fill="#3f5044", font_size="11.5", font_weight="600"),
            _svg_el("rect", x=pad_l + 245, y=10, width=12, height=12, rx=3, fill="#245b3a"),
            _svg_el("text", new_label, x=pad_l + 263, y=20, fill="#17251c", font_size="11.5", font_weight="700"),
        ]
    )

    # Horizontal gridlines at 0, 25, 50, 75, 100
    for pct in (0, 25, 50, 75, 100):
        y = pad_t + plot_h * (1.0 - pct / 100.0)
        stroke = "#b9c7b4" if pct == 0 else "#e4ebe0"
        elements.append(_svg_el("line", x1=pad_l, y1=f"{y:.1f}", x2=width - pad_r, y2=f"{y:.1f}", stroke=stroke, stroke_width="1"))
        elements.append(
            _svg_el(
                "text",
                f"{pct}%",
                x=pad_l - 8,
                y=f"{y + 4:.1f}",
                text_anchor="end",
                fill="#59695e",
                font_size="10.5",
            )
        )

    for idx, item in enumerate(categories):
        cx = pad_l + (idx + 0.5) * slot_w
        old_val = item.get("old")
        new_val = float(item["new"])
        bar_w = min(34.0, slot_w * 0.27)
        gap = 6.0

        if old_val is not None:
            old_f = float(old_val)
            old_h = max(2.0, plot_h * (old_f / 100.0)) if old_f > 0 else 2.0
            old_x = cx - bar_w - gap / 2.0
            old_y = pad_t + plot_h - old_h
            elements.append(_svg_el("rect", x=f"{old_x:.1f}", y=f"{old_y:.1f}", width=f"{bar_w:.1f}", height=f"{old_h:.1f}", rx=4, fill="#75857a"))
            elements.append(
                _svg_el(
                    "text",
                    f"{old_f:.1f}%",
                    x=f"{old_x + bar_w / 2.0:.1f}",
                    y=f"{old_y - 5:.1f}",
                    text_anchor="middle",
                    fill="#4c5c51",
                    font_size="10.5",
                    font_weight="650",
                )
            )
            new_x = cx + gap / 2.0
        else:
            new_x = cx - bar_w / 2.0

        new_h = max(2.0, plot_h * (new_val / 100.0)) if new_val > 0 else 2.0
        new_y = pad_t + plot_h - new_h
        elements.append(_svg_el("rect", x=f"{new_x:.1f}", y=f"{new_y:.1f}", width=f"{bar_w:.1f}", height=f"{new_h:.1f}", rx=4, fill="#245b3a"))
        elements.append(
            _svg_el(
                "text",
                f"{new_val:.1f}%",
                x=f"{new_x + bar_w / 2.0:.1f}",
                y=f"{new_y - 5:.1f}",
                text_anchor="middle",
                fill="#19462c",
                font_size="11",
                font_weight="700",
            )
        )

        # Category label and optional subnote
        label_y = pad_t + plot_h + 18
        elements.append(
            _svg_el(
                "text",
                item["label"],
                x=f"{cx:.1f}",
                y=f"{label_y:.1f}",
                text_anchor="middle",
                fill="#17251c",
                font_size="11",
                font_weight="650",
            )
        )
        if item.get("note"):
            elements.append(
                _svg_el(
                    "text",
                    item["note"],
                    x=f"{cx:.1f}",
                    y=f"{label_y + 14:.1f}",
                    text_anchor="middle",
                    fill="#59695e",
                    font_size="9.5",
                )
            )

    return Svg(
        *elements,
        viewBox=f"0 0 {width} {height}",
        cls="svg-chart",
        role="img",
        aria_label=aria_label,
    )


def confusion_matrix_svg(matrix: dict[str, dict[str, int]], aria_label: str):
    """Render a 4x4 confusion matrix heatmap in pure FastHTML SVG."""
    width = 320
    height = 285
    pad_l, pad_t = 68, 44
    cell = 56
    elements = [
        _svg_el("text", "Prediksi model", x=pad_l + cell * 2, y=15, text_anchor="middle", fill="#59695e", font_size="10.5", font_weight="600"),
    ]

    for c_idx, pred_key in enumerate(CLASS_ORDER):
        cx = pad_l + c_idx * cell + cell / 2.0
        elements.append(
            _svg_el(
                "text",
                CLASS_SHORT_LABELS[pred_key],
                x=f"{cx:.1f}",
                y=pad_t - 10,
                text_anchor="middle",
                fill="#17251c",
                font_size="10.5",
                font_weight="650",
            )
        )

    for r_idx, true_key in enumerate(CLASS_ORDER):
        row = matrix[true_key]
        row_total = max(1, sum(row.values()))
        ry = pad_t + r_idx * cell
        elements.append(
            _svg_el(
                "text",
                CLASS_SHORT_LABELS[true_key],
                x=pad_l - 8,
                y=f"{ry + cell / 2.0 + 4:.1f}",
                text_anchor="end",
                fill="#17251c",
                font_size="10.5",
                font_weight="650",
            )
        )
        for c_idx, pred_key in enumerate(CLASS_ORDER):
            val = int(row.get(pred_key, 0))
            frac = val / float(row_total)
            rx = pad_l + c_idx * cell
            if true_key == pred_key:
                # Diagonal green shade
                r = int(round(240 - 204 * frac))
                g = int(round(245 - 154 * frac))
                b = int(round(238 - 180 * frac))
            else:
                # Off-diagonal warm amber/coral tint for mistakes
                r = int(round(249 - 15 * frac))
                g = int(round(250 - 115 * frac))
                b = int(round(247 - 165 * frac))
            fill = f"rgb({r},{g},{b})"
            text_color = "#ffffff" if (true_key == pred_key and frac >= 0.55) or (true_key != pred_key and frac >= 0.65) else "#17251c"
            elements.append(
                _svg_el(
                    "rect",
                    x=rx + 2,
                    y=ry + 2,
                    width=cell - 4,
                    height=cell - 4,
                    rx=6,
                    fill=fill,
                    stroke="#d5ded1",
                    stroke_width="1",
                )
            )
            elements.append(
                _svg_el(
                    "text",
                    str(val),
                    x=f"{rx + cell / 2.0:.1f}",
                    y=f"{ry + cell / 2.0 + 4.5:.1f}",
                    text_anchor="middle",
                    fill=text_color,
                    font_size="12",
                    font_weight="700" if true_key == pred_key else "600",
                )
            )

    return Svg(
        *elements,
        viewBox=f"0 0 {width} {height}",
        cls="svg-chart is-matrix",
        role="img",
        aria_label=aria_label,
    )


def comparison_page(header_node, model_info: dict | None = None):
    """Render the full model comparison & weakness analysis page in FastHTML."""
    live = _load_live_artifacts()
    eval_data = live.get("evaluation") or {}
    parity_data = live.get("onnx_parity") or {}
    field_cm = live.get("field_test_cm") or BENCHMARK_SUMMARY["field_test_cm_default"]

    domain_rows = list(BENCHMARK_SUMMARY["domain_accuracy"])
    if eval_data.get("field_test_accuracy") is not None:
        domain_rows[3] = {
            "label": "Field Test Internal",
            "old": None,
            "new": round(float(eval_data["field_test_accuracy"]) * 100.0, 1),
            "note": f"n={int(eval_data.get('field_test_samples', 381))} (khusus model baru)",
        }

    field_acc_txt = f"{float(eval_data['field_test_accuracy']) * 100:.1f}%" if "field_test_accuracy" in eval_data else "84.3%"
    field_f1_txt = f"{float(eval_data['field_test_macro_f1']) * 100:.1f}%" if "field_test_macro_f1" in eval_data else "83.9%"
    parity_txt = (
        f"{float(parity_data['top1_agreement']) * 100:.0f}% ({int(parity_data.get('samples', 923))} sampel)"
        if "top1_agreement" in parity_data
        else "100% (923 sampel)"
    )

    kpis = Div(
        Div(Span("PlantDoc TEST (33 foto)", cls="kpi-label"), Span("45.5% -> 87.9%", cls="kpi-value"), Span("+42.4 poin akurasi foto nyata", cls="kpi-sub"), cls="kpi-card"),
        Div(Span("PlantCity (240 berstrata)", cls="kpi-label"), Span("29.6% -> 67.1%", cls="kpi-value"), Span("Macro F1: 19.0% -> 68.2%", cls="kpi-sub"), cls="kpi-card"),
        Div(Span("Recall Daun Sehat", cls="kpi-label"), Span("0.0% -> 96.7%", cls="kpi-value"), Span("Pada PlantCity (87.5% di PlantDoc)", cls="kpi-sub"), cls="kpi-card"),
        Div(Span("Field Test & Paritas ONNX", cls="kpi-label"), Span(f"{field_acc_txt} · {parity_txt}", cls="kpi-value"), Span(f"Macro F1 internal: {field_f1_txt}", cls="kpi-sub"), cls="kpi-card"),
        cls="kpi-grid",
    )

    charts_row_1 = Div(
        Div(
            H2("Akurasi Lintas Domain: Model Lama vs Model Baru"),
            P(
                "Model lama unggul tipis di foto studio PlantVillage (96.2%), tetapi anjlok di foto kebun nyata. "
                "Model baru menjaga akurasi tinggi di foto lapangan.",
                cls="chart-caption",
            ),
            grouped_bar_chart_svg(
                domain_rows,
                aria_label="Grafik batang perbandingan akurasi model lama dan baru di empat dataset.",
            ),
            cls="panel chart-card",
        ),
        Div(
            H2("Recall Per Kelas: PlantDoc TEST (33 Foto)"),
            P(
                "Model lama gagal total mengenali daun sehat (0%) dan leaf mold (0%). Model baru stabil di atas 80% pada seluruh empat kelas.",
                cls="chart-caption",
            ),
            grouped_bar_chart_svg(
                BENCHMARK_SUMMARY["plantdoc_per_class_recall"],
                aria_label="Grafik batang recall per kelas pada PlantDoc TEST.",
            ),
            cls="panel chart-card",
        ),
        cls="chart-grid",
    )

    charts_row_2 = Div(
        Div(
            H2("Recall Per Kelas: PlantCity (240 Sampel Berstrata)"),
            P(
                "60 foto per kelas dari PlantCity (Pakistan, luar data latih). Daun sehat mencapai 96.7%, tetapi recall late (46.7%) dan mold (56.7%) masih bisa ditingkatkan.",
                cls="chart-caption",
            ),
            grouped_bar_chart_svg(
                BENCHMARK_SUMMARY["plantcity_per_class_recall"],
                aria_label="Grafik batang recall per kelas pada 240 sampel PlantCity.",
            ),
            cls="panel chart-card",
        ),
        Div(
            H2("Matriks Kekeliruan: PlantCity (Model Lama vs Baru)"),
            P(
                "Baris = label asli, Kolom = prediksi. Model lama menebak hampir semua foto sebagai Early/Late; model baru bersih di Healthy dan hanya kadang condong ke Early pada Late/Mold.",
                cls="chart-caption",
            ),
            Div(
                Div(
                    H3("Model Lama (29.6%)"),
                    confusion_matrix_svg(BENCHMARK_SUMMARY["plantcity_cm_old"], aria_label="Confusion matrix model lama di PlantCity"),
                    cls="matrix-box",
                ),
                Div(
                    H3("Model Baru (67.1%)"),
                    confusion_matrix_svg(BENCHMARK_SUMMARY["plantcity_cm_new"], aria_label="Confusion matrix model baru di PlantCity"),
                    cls="matrix-box",
                ),
                Div(
                    H3("Baru · Field Test (84.3%)"),
                    confusion_matrix_svg(field_cm, aria_label="Confusion matrix model baru pada Field Test internal 381 foto"),
                    cls="matrix-box",
                ),
                cls="matrix-grid",
            ),
            cls="panel chart-card",
        ),
        cls="chart-grid",
    )

    weaknesses = Section(
        Div(
            H2("Kekurangan Model Baru & Rekomendasi Peningkatan"),
            Div(
                Div(
                    H3("1. Bias ke kelas Early saat ragu antar penyakit"),
                    P(
                        "Pada uji domain baru PlantCity (240 sampel), 32/60 foto Late Blight dan 24/60 foto Leaf Mold salah masuk ke Early Blight "
                        "(di Field Test internal 381 foto juga 16/94 Late tertukar ke Early).",
                    ),
                    P(Strong("Perbaikan:"), " tambah foto lapangan asli kelas Late & Mold (terutama permukaan bawah daun), plus augmentasi variasi pencahayaan/bayangan kebun."),
                    cls="finding-card",
                ),
                Div(
                    H3("2. Belum ada kelas penolakan (Unknown / luar cakupan)"),
                    P(
                        "Model hanya mengenal 4 kelas target. Penyakit tomat lain (mis. Septoria atau Bacterial Spot) atau foto non-tomat tetap dipaksa memilih satu dari 4 label, "
                        "hanya diberi tanda ragu bila skor < 62%.",
                    ),
                    P(Strong("Perbaikan:"), " tambahkan kelas ke-5 Unknown dari foto penyakit tomat non-target & daun lain, atau deteksi OOD berbasis embedding."),
                    cls="finding-card",
                ),
                Div(
                    H3("3. Ukuran 191 MB, latensi CPU ~0.8 detik & ambang CAM"),
                    P(
                        "ConvNeXt-Small 384px + 2-view TTA berukuran 191.18 MB (~0.7–0.8 detik/foto di CPU), dan pada bercak yang tersebar tipis (mis. sebagian foto Mold) kotak Grad-CAM bisa tidak muncul jika skor komponen di bawah ambang.",
                    ),
                    P(Strong("Perbaikan:"), " pertimbangkan knowledge distillation ke ConvNeXt-Tiny/Nano bila butuh CPU lebih cepat, dan kalibrasi ambang komponen Grad-CAM pada foto Mold."),
                    cls="finding-card",
                ),
                cls="findings-grid",
            ),
            cls="panel",
        ),
        cls="comparison-section",
    )

    summary_table = Section(
        Div(
            H2("Ringkasan Angka Uji Terukur"),
            Div(
                Table(
                    Thead(Tr(Th("Dataset uji"), Th("Model lama"), Th("Model baru"), Th("Catatan cakupan"))),
                    Tbody(
                        Tr(Td("PlantVillage (Lab held-out)"), Td("96.2% (n=817)"), Td("97.4% (n=542)"), Td("Domain studio berlatar seragam")),
                        Tr(Td("Field Test Internal"), Td("—"), Td(f"{field_acc_txt} (n={int(eval_data.get('field_test_samples', 381))})"), Td(f"PlantWild + PlantDoc TRAIN bbox, Macro F1 {field_f1_txt}")),
                        Tr(Td("PlantDoc Official TEST"), Td("45.5% (15/33)"), Td("87.9% (29/33)"), Td("Penuh 4 kelas target, tidak dipakai training")),
                        Tr(Td("PlantCity Eksternal (Pakistan)"), Td("29.6% (71/240) · 28.6% (1.458)"), Td("67.1% (161/240)"), Td("240 sampel acak berstrata 60/kelas (seed=42)")),
                    ),
                ),
                cls="table-wrap",
            ),
            cls="panel",
        ),
        cls="comparison-section",
    )

    return (
        Title("Perbandingan Model — PlantDoc AI"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Meta(
            name="description",
            content="Grafik perbandingan performa model lama MobileNetV2 dan model baru ConvNeXt-Small pada data studio dan foto kebun nyata.",
        ),
        Meta(name="theme-color", content="#f4f6f1"),
        header_node,
        Main(
            Div(
                H1("Perbandingan Model Lama vs Baru"),
                P(
                    "Grafik server-side FastHTML SVG dari hasil evaluasi nyata di dataset studio, PlantDoc TEST, dan sampel lapangan PlantCity.",
                    cls="intro-copy",
                ),
                cls="intro",
            ),
            kpis,
            charts_row_1,
            charts_row_2,
            weaknesses,
            summary_table,
            cls="container",
            lang="id",
        ),
    )
