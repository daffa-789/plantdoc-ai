import json
from fasthtml.common import *


DISPLAY_NAMES = {
    "healthy": "Daun sehat",
    "early": "Bercak kering (Early blight)",
    "late": "Busuk daun (Late blight)",
    "mold": "Jamur daun (Leaf mold)",
    "unknown": "Di luar cakupan (Unknown)",
}

CLASS_DESCRIPTIONS = {
    "healthy": "Tidak tampak gejala penyakit yang dikenali model pada foto ini.",
    "early": "Bercak cokelat tua atau hitam, sering berbentuk lingkaran berlapis; biasanya mulai terlihat pada daun yang lebih tua.",
    "late": "Bercak gelap tidak beraturan yang dapat tampak basah dan meluas cepat, terutama saat udara lembap.",
    "mold": "Bagian atas daun dapat tampak kekuningan; sisi bawahnya bisa ditumbuhi lapisan jamur zaitun atau keabu-abuan.",
    "unknown": "Foto tidak paling cocok dengan empat kondisi daun tomat yang dikenali. Ini bukan nama penyakit tertentu.",
}


def score_items(result: dict):
    items = []
    for key, score in result["predictions"].items():
        name = DISPLAY_NAMES.get(key, key)
        items.append(
            Li(
                Div(Strong(name, cls="score-name"), Span(f"{score:.1%}", cls="score-value")),
                Progress(
                    value=score,
                    max=1,
                    cls="score-bar",
                    aria_label=f"Skor {name}",
                ),
                cls="score-item",
            )
        )
    return items


def localization_section(result: dict):
    visuals = result.get("visuals") or {}
    preview_url = visuals.get("preview_data_url")
    if not preview_url:
        return None

    localization = result.get("localization") or {}
    boxes = localization.get("boxes") or []
    supported = bool(localization.get("supported"))
    heatmap_url = visuals.get("heatmap_data_url")
    top_key = result.get("top_key")
    confidence = float(result.get("confidence", 0.0))
    uncertain = bool(result.get("uncertain"))

    overlays = [
        Img(
            src=preview_url,
            alt="Foto daun yang dianalisis",
            cls="localization-photo",
        )
    ]
    if heatmap_url:
        overlays.append(
            Img(
                src=heatmap_url,
                alt="",
                aria_hidden="true",
                cls="localization-heatmap",
            )
        )

    for idx, box in enumerate(boxes):
        left_pct = float(box["norm_x1"]) * 100.0
        top_pct = float(box["norm_y1"]) * 100.0
        width_pct = (float(box["norm_x2"]) - float(box["norm_x1"])) * 100.0
        height_pct = (float(box["norm_y2"]) - float(box["norm_y1"])) * 100.0
        box_cls = "focus-box is-uncertain" if box.get("uncertain") else "focus-box is-disease"
        label_cls = "focus-box-label"
        if top_pct < 16.0:
            label_cls += " is-inside"
        if left_pct > 55.0:
            label_cls += " is-right"
        label_text = f"{box['label_name']} · {float(box['confidence']):.1f}%"
        overlays.append(
            Div(
                Span(label_text, cls=label_cls),
                cls=box_cls,
                style=f"left:{left_pct:.3f}%;top:{top_pct:.3f}%;width:{width_pct:.3f}%;height:{height_pct:.3f}%;",
                aria_label=f"Area fokus {idx + 1}: {label_text}",
            )
        )

    if top_key == "healthy":
        overlays.append(
            Span(f"Daun sehat · {confidence:.1f}%", cls="healthy-photo-badge")
        )

    toolbar_items = []
    if heatmap_url:
        toolbar_items.append(
            Label(
                Input(type="checkbox", cls="heatmap-toggle-input"),
                Span("Tampilkan peta panas (Grad-CAM)"),
                cls="heatmap-toggle",
            )
        )
    if boxes:
        toolbar_items.append(
            Button(
                "Unduh gambar beranotasi",
                type="button",
                cls="text-button download-annotated-btn",
            )
        )

    if boxes:
        note_text = (
            "Kotak menandai area fokus gejala pada foto menurut model (estimasi visual Grad-CAM, "
            "bukan deteksi objek multi-penyakit independen)."
        )
        if uncertain:
            note_text = (
                "Skor model masih rendah; kotak hanya menunjukkan area yang paling memengaruhi prediksi sementara."
            )
    elif top_key == "healthy":
        note_text = "Daun diprediksi sehat sehingga tidak ada area penyakit yang dikotaki."
    elif supported:
        note_text = "Tidak ada area gejala dominan yang melampaui ambang penandaan kotak."
    else:
        note_text = (
            "Kotak lokasi gejala belum aktif pada model saat ini; gunakan model.onnx dual-output "
            "untuk menampilkan kotak fokus dan peta panas."
        )

    children = [
        Div(
            Div(*overlays, cls="localization-frame"),
            cls="localization-stage",
        )
    ]
    if toolbar_items:
        children.append(Div(*toolbar_items, cls="localization-toolbar"))
    children.append(P(note_text, cls="localization-note"))

    return Div(
        *children,
        cls="localization-section",
        data_boxes=json.dumps(boxes),
        data_top_key=str(top_key or ""),
    )


def result_section(result: dict | None, error: str | None):
    if error:
        return Section(
            Article(
                Div(
                    H2("Hasil pemeriksaan", id="result-heading"),
                    Span("Belum selesai", cls="result-badge is-error"),
                    cls="result-heading",
                ),
                H3("Foto belum bisa dianalisis"),
                P(error, role="alert"),
                P("Coba foto daun tomat yang jelas, atau pilih JPG, PNG, atau WEBP lain."),
                cls="result-card is-error",
            ),
            cls="results",
            aria_labelledby="result-heading",
        )

    if result is None:
        return Div()

    confidence = result["confidence"]
    if result["rejected"]:
        return Section(
            Article(
                Div(
                    H2("Hasil pemeriksaan", id="result-heading"),
                    Span("Di luar cakupan", cls="result-badge is-rejected"),
                    cls="result-heading",
                ),
                Div(
                    Div(
                        H3(DISPLAY_NAMES.get("unknown")),
                        P(CLASS_DESCRIPTIONS["unknown"], cls="result-subtitle"),
                    ),
                    Div(
                        P(Strong("Skor kelas Unknown"), cls="confidence-label"),
                        P(f"{confidence:.1f}%", cls="confidence-value"),
                        Progress(
                            value=confidence / 100,
                            max=1,
                            aria_label="Skor unknown",
                        ),
                        cls="confidence",
                    ),
                    cls="result-summary",
                ),
                P(
                    "Model memilih kelas Unknown karena gambar ini paling tidak "
                    "sesuai dengan empat kelas target. Ini bukan jaminan bahwa "
                    "semua gambar di luar cakupan akan tertolak.",
                    cls="result-message",
                ),
                Details(
                    Summary("Lihat skor semua kelas"),
                    Ul(*score_items(result), cls="score-list"),
                ),
                cls="result-card is-rejected",
            ),
            cls="results",
            aria_labelledby="result-heading",
        )

    uncertain = result["uncertain"]
    state_class = "is-uncertain" if uncertain else "is-prediction"
    badge_text = "Perlu foto lebih jelas" if uncertain else "Prediksi tersedia"
    message = (
        "Skor model masih rendah. Coba foto daun yang lebih fokus dengan "
        "pencahayaan merata."
        if uncertain
        else "Prediksi ini merupakan informasi awal, bukan diagnosis pasti "
        "kondisi tanaman."
    )
    return Section(
        Article(
            Div(
                H2("Hasil pemeriksaan", id="result-heading"),
                Span(badge_text, cls=f"result-badge {state_class}"),
                cls="result-heading",
            ),
            Div(
                Div(
                    H3(DISPLAY_NAMES.get(result["top_key"], result["top_name"])),
                    P(CLASS_DESCRIPTIONS.get(result["top_key"], ""), cls="result-subtitle"),
                ),
                Div(
                    P(Strong("Skor prediksi"), cls="confidence-label"),
                    P(f"{confidence:.1f}%", cls="confidence-value"),
                    Progress(
                        value=confidence / 100,
                        max=1,
                        aria_label="Skor prediksi",
                    ),
                    cls="confidence",
                ),
                cls="result-summary",
            ),
            localization_section(result),
            P(message, cls="result-message"),
            Details(
                Summary("Lihat skor semua kelas"),
                Ul(*score_items(result), cls="score-list"),
            ),
            cls=f"result-card {state_class}",
        ),
        cls="results",
        aria_labelledby="result-heading",
    )


def site_header(model_info: dict | None = None, active_path: str = "/"):
    model_info = model_info or {}
    class_keys = model_info.get("classes", [])
    supports_unknown = bool(model_info.get("supports_unknown"))
    supports_localization = bool(model_info.get("supports_localization"))
    target_class_count = len(class_keys) - int(supports_unknown)
    base_status = (
        f"Model lokal · {target_class_count} kelas + Unknown"
        if supports_unknown
        else f"Model lokal · {target_class_count} kelas tanpa Unknown"
    )
    model_status = (
        f"{base_status} · kotak fokus aktif"
        if supports_localization
        else base_status
    )
    return Header(
        Div(
            Nav(
                A(
                    Svg(
                        Path(
                            d="M19.5 4.5c-7.2.2-12.4 2.8-13.8 7.8-1 3.6 1.8 6.7 5.3 6.2 5-.7 7.6-6.1 8.5-14Z",
                            fill="none",
                            stroke="currentColor",
                            stroke_width="1.8",
                            stroke_linecap="round",
                            stroke_linejoin="round",
                        ),
                        Path(
                            d="M4 20c2.8-5.1 6.3-8.6 11-11.3",
                            fill="none",
                            stroke="currentColor",
                            stroke_width="1.8",
                            stroke_linecap="round",
                            stroke_linejoin="round",
                        ),
                        viewBox="0 0 24 24",
                        cls="brand-mark",
                        aria_hidden="true",
                    ),
                    Strong("PlantDoc AI"),
                    href="/",
                    cls="brand",
                ),
                Div(
                    A(
                        "Pemeriksaan",
                        href="/",
                        cls="nav-link is-active" if active_path == "/" else "nav-link",
                        aria_current="page" if active_path == "/" else None,
                    ),
                    A(
                        "Perbandingan Model",
                        href="/perbandingan",
                        cls="nav-link is-active" if active_path == "/perbandingan" else "nav-link",
                        aria_current="page" if active_path == "/perbandingan" else None,
                    ),
                    cls="nav-links",
                ),
                aria_label="Navigasi utama",
                cls="site-nav",
            ),
            P(
                Span(cls="status-dot", aria_hidden="true"),
                model_status,
                cls="model-status",
            ),
            cls="container header-inner",
        )
    )


def page(result: dict | None = None, error: str | None = None, model_info: dict | None = None):
    return (
        Title("PlantDoc AI — Pemeriksaan Daun Tomat"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Meta(
            name="description",
            content="Pemeriksaan awal kondisi daun tomat dengan model PlantDoc yang berjalan lokal.",
        ),
        Meta(name="theme-color", content="#f4f6f1"),
        site_header(model_info=model_info, active_path="/"),
        Main(
            Div(
                Article(
                    H2("Unggah foto daun"),
                    Form(
                        Div(
                            Label(
                                Div(
                                    Span("Pilih atau jatuhkan foto daun tomat di sini", cls="upload-title"),
                                    Span("Satu foto untuk setiap analisis · JPG, PNG, atau WEBP", cls="upload-hint"),
                                ),
                                For="leaf-photo",
                                cls="upload-dropzone",
                                id="upload-dropzone",
                            ),
                            Input(
                                type="file",
                                name="file",
                                id="leaf-photo",
                                accept=".jpg,.jpeg,.png,.webp",
                                aria_describedby="file-help",
                                required=True,
                                cls="visually-hidden",
                            ),
                            Div(
                                Img(src="", alt="Pratinjau foto daun", id="photo-preview", cls="photo-preview"),
                                Div(
                                    P("", id="selected-filename", cls="selected-filename"),
                                    Button("Ganti foto", type="button", id="clear-photo", cls="text-button"),
                                    cls="preview-meta",
                                ),
                                id="preview-panel",
                                cls="preview-panel",
                                hidden=True,
                            ),
                            P("Pilih satu daun utama dan pastikan permukaannya terlihat jelas.", id="file-help", cls="field-help"),
                            cls="field",
                        ),
                        Button(
                            Span("Analisis foto", id="analyze-label"),
                            Svg(
                                Path(
                                    d="M5 12h14m-5-5 5 5-5 5",
                                    fill="none",
                                    stroke="currentColor",
                                    stroke_width="1.8",
                                    stroke_linecap="round",
                                    stroke_linejoin="round",
                                ),
                                viewBox="0 0 24 24",
                                cls="button-icon",
                                aria_hidden="true",
                            ),
                            Span("", cls="button-spinner", id="analyze-spinner", aria_hidden="true", hidden=True),
                            type="submit",
                            cls="primary-button",
                            id="analyze-button",
                            disabled=True,
                        ),
                        action="/analyze",
                        method="post",
                        enctype="multipart/form-data",
                        id="analyze-form",
                    ),
                    P("", id="analysis-status", cls="analysis-status", role="status", aria_live="polite"),
                    P(
                        "Foto diproses oleh model lokal dan tidak disimpan aplikasi.",
                        cls="privacy-note",
                    ),
                    cls="panel",
                ),
                cls="workspace",
            ),
            Div(result_section(result, error), id="results-region"),
            cls="container",
            lang="id",
        ),
        Script("""
        (() => {
          const input = document.getElementById('leaf-photo');
          const form = document.getElementById('analyze-form');
          const previewPanel = document.getElementById('preview-panel');
          const preview = document.getElementById('photo-preview');
          const filename = document.getElementById('selected-filename');
          const clearButton = document.getElementById('clear-photo');
          const analyzeButton = document.getElementById('analyze-button');
          const analyzeLabel = document.getElementById('analyze-label');
          const spinner = document.getElementById('analyze-spinner');
          const status = document.getElementById('analysis-status');
          const results = document.getElementById('results-region');
          let previewUrl = null;

          const clearResults = () => { results.replaceChildren(); };
          const showFile = (file) => {
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = URL.createObjectURL(file);
            preview.src = previewUrl;
            filename.textContent = file.name;
            previewPanel.hidden = false;
            analyzeButton.disabled = false;
            status.textContent = 'Foto siap dianalisis.';
          };

          input.addEventListener('change', () => {
            clearResults();
            if (input.files && input.files[0]) showFile(input.files[0]);
            else {
              previewPanel.hidden = true;
              analyzeButton.disabled = true;
              status.textContent = '';
            }
          });

          const dropzone = document.getElementById('upload-dropzone');
          ['dragenter', 'dragover'].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropzone.classList.add('is-dragging');
          }));
          ['dragleave', 'drop'].forEach((eventName) => dropzone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropzone.classList.remove('is-dragging');
          }));
          dropzone.addEventListener('drop', (event) => {
            const file = event.dataTransfer && event.dataTransfer.files[0];
            if (!file) return;
            if (!file.type.startsWith('image/')) {
              status.textContent = 'Pilih berkas gambar JPG, PNG, atau WEBP.';
              return;
            }
            const transfer = new DataTransfer();
            transfer.items.add(file);
            input.files = transfer.files;
            input.dispatchEvent(new Event('change', { bubbles: true }));
          });

          clearButton.addEventListener('click', () => {
            input.value = '';
            previewPanel.hidden = true;
            preview.removeAttribute('src');
            filename.textContent = '';
            analyzeButton.disabled = true;
            status.textContent = 'Foto dihapus. Pilih foto untuk memulai analisis baru.';
            clearResults();
            if (previewUrl) URL.revokeObjectURL(previewUrl);
            previewUrl = null;
            input.focus();
          });

          form.addEventListener('submit', async (event) => {
            event.preventDefault();
            if (!input.files || !input.files[0]) {
              status.textContent = 'Pilih satu foto daun terlebih dahulu.';
              input.focus();
              return;
            }
            analyzeButton.disabled = true;
            analyzeButton.setAttribute('aria-busy', 'true');
            analyzeLabel.textContent = 'Sedang menganalisis…';
            spinner.hidden = false;
            status.textContent = 'Foto sedang dianalisis oleh model lokal. Mohon tunggu.';
            try {
              const response = await fetch(form.action, { method: 'POST', body: new FormData(form) });
              const html = await response.text();
              const parsed = new DOMParser().parseFromString(html, 'text/html');
              const nextResults = parsed.getElementById('results-region');
              if (!response.ok || !nextResults) throw new Error('Hasil analisis belum dapat ditampilkan. Coba lagi.');
              results.innerHTML = nextResults.innerHTML;
              status.textContent = 'Analisis selesai. Pilih foto lain untuk memulai pemeriksaan baru.';
              input.value = '';
              results.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            } catch (error) {
              status.textContent = error.message || 'Koneksi ke model terputus. Coba lagi.';
              analyzeButton.disabled = false;
            } finally {
              analyzeButton.removeAttribute('aria-busy');
              analyzeLabel.textContent = 'Analisis foto';
              spinner.hidden = true;
            }
          });

          results.addEventListener('change', (event) => {
            const toggle = event.target.closest('.heatmap-toggle-input');
            if (!toggle) return;
            const section = toggle.closest('.localization-section');
            if (section) section.classList.toggle('show-heatmap', toggle.checked);
          });

          results.addEventListener('click', (event) => {
            const btn = event.target.closest('.download-annotated-btn');
            if (!btn) return;
            const section = btn.closest('.localization-section');
            const photo = section && section.querySelector('.localization-photo');
            if (!section || !photo || !photo.naturalWidth) return;

            const w = photo.naturalWidth;
            const h = photo.naturalHeight;
            const canvas = document.createElement('canvas');
            canvas.width = w;
            canvas.height = h;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(photo, 0, 0, w, h);

            const heatmap = section.querySelector('.localization-heatmap');
            const toggle = section.querySelector('.heatmap-toggle-input');
            if (heatmap && toggle && toggle.checked) {
              ctx.save();
              ctx.globalAlpha = 0.65;
              ctx.drawImage(heatmap, 0, 0, w, h);
              ctx.restore();
            }

            let boxes = [];
            try { boxes = JSON.parse(section.dataset.boxes || '[]'); } catch (_) {}
            const scale = Math.max(0.65, Math.max(w, h) / 640);
            const lineWidth = 3 * scale;
            const fontSize = Math.round(14 * scale);
            ctx.font = `600 ${fontSize}px system-ui, -apple-system, sans-serif`;
            ctx.textBaseline = 'middle';

            for (const box of boxes) {
              const bx = box.norm_x1 * w;
              const by = box.norm_y1 * h;
              const bw = (box.norm_x2 - box.norm_x1) * w;
              const bh = (box.norm_y2 - box.norm_y1) * h;
              const color = box.uncertain ? '#b45309' : '#dc2626';

              ctx.save();
              ctx.lineWidth = lineWidth + 2 * scale;
              ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
              ctx.strokeRect(bx, by, bw, bh);
              ctx.lineWidth = lineWidth;
              ctx.strokeStyle = color;
              ctx.fillStyle = box.uncertain ? 'rgba(180, 83, 9, 0.10)' : 'rgba(220, 38, 38, 0.10)';
              ctx.fillRect(bx, by, bw, bh);
              ctx.strokeRect(bx, by, bw, bh);

              const label = `${box.label_name} · ${Number(box.confidence).toFixed(1)}%`;
              const padX = 9 * scale;
              const pillH = Math.round(25 * scale);
              const pillW = Math.min(w - 8 * scale, ctx.measureText(label).width + padX * 2);
              const pillX = Math.max(4 * scale, Math.min(bx, w - pillW - 4 * scale));
              const pillY = by >= pillH + 6 * scale ? by - pillH - 2 * scale : by + 4 * scale;

              ctx.fillStyle = color;
              ctx.beginPath();
              if (ctx.roundRect) ctx.roundRect(pillX, pillY, pillW, pillH, 6 * scale);
              else ctx.rect(pillX, pillY, pillW, pillH);
              ctx.fill();

              ctx.fillStyle = '#ffffff';
              ctx.fillText(label, pillX + padX, pillY + pillH / 2 + 0.5);
              ctx.restore();
            }

            const topKey = section.dataset.topKey || 'hasil';
            const link = document.createElement('a');
            link.download = `plantdoc-fokus-${topKey}.png`;
            link.href = canvas.toDataURL('image/png');
            link.click();
          });
        })();
        """),
    )
