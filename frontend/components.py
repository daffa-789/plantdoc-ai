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


def page(result: dict | None = None, error: str | None = None, model_info: dict | None = None):
    model_info = model_info or {}
    class_keys = model_info.get("classes", [])
    supports_unknown = bool(model_info.get("supports_unknown"))
    target_class_count = len(class_keys) - int(supports_unknown)
    model_status = (
        f"Model lokal · {target_class_count} kelas + Unknown"
        if supports_unknown
        else f"Model lokal · {target_class_count} kelas tanpa Unknown"
    )
    scope_message = (
        "Kelas Unknown menampung contoh di luar empat kelas target. Model dapat "
        "menolak sebagian gambar asing, tetapi tidak menjamin semua tanaman atau "
        "objek di luar cakupan akan dikenali sebagai Unknown."
        if supports_unknown
        else "Model ini hanya dilatih untuk empat kelas daun tomat. Gambar di luar "
        "cakupan tetap dapat dipaksa menjadi salah satu kelas; skor rendah hanya "
        "menandai prediksi yang perlu diperiksa ulang."
    )
    return (
        Title("PlantDoc AI — Pemeriksaan Daun Tomat"),
        Meta(name="viewport", content="width=device-width, initial-scale=1"),
        Meta(
            name="description",
            content="Pemeriksaan awal kondisi daun tomat dengan model PlantDoc yang berjalan lokal.",
        ),
        Meta(name="theme-color", content="#f4f6f1"),
        Header(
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
                    aria_label="Navigasi utama",
                ),
                P(
                    Span(cls="status-dot", aria_hidden="true"),
                    model_status,
                    cls="model-status",
                ),
                cls="container header-inner",
            )
        ),
        Main(
            Section(
                H1("Periksa kondisi daun tomat."),
                P(
                    "Unggah satu foto daun tomat untuk memperoleh prediksi kelas "
                    "dan skor keyakinan model."
                ),
                cls="intro",
            ),
            Div(
                Article(
                    H2("Unggah foto daun"),
                    P("Gunakan foto yang jelas agar model memiliki cukup detail untuk dianalisis."),
                    Form(
                        Div(
                            Label("Foto daun", For="leaf-photo"),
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
                Aside(
                    H2("Agar hasil lebih stabil"),
                    Ul(
                        Li(Strong("Satu daun utama"), P("Model menilai seluruh foto, bukan memotong atau menghitung daun otomatis.")),
                        Li(Strong("Fokus tajam"), P("Detail permukaan daun harus terlihat.")),
                        Li(Strong("Cahaya merata"), P("Hindari bayangan kuat dan cahaya dari belakang.")),
                        cls="tip-list",
                    ),
                    Hr(),
                    H3("Arti hasil model"),
                    P(
                        "Early blight dan late blight adalah dua penyakit berbeda, "
                        "bukan urutan tahap awal dan tahap lanjut.",
                        cls="class-guide-intro",
                    ),
                    Ul(
                        *(
                            Li(
                                Strong(DISPLAY_NAMES.get(key, key)),
                                P(CLASS_DESCRIPTIONS.get(key, "")),
                                cls="class-guide-item",
                            )
                            for key in class_keys
                        ),
                        cls="class-list",
                    ),
                    P(scope_message, cls="scope-note"),
                    cls="guidance",
                ),
                cls="workspace",
            ),
            Div(result_section(result, error), id="results-region"),
            cls="container",
            lang="id",
        ),
        Footer(
            P(
                "Gunakan hasil sebagai informasi awal, bukan pengganti pemeriksaan "
                "ahli tanaman."
            ),
            cls="container disclaimer",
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
        })();
        """),
    )
