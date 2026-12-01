APP_CSS = """
:root {
    color-scheme: light;
    --background: #f4f6f1;
    --surface: #ffffff;
    --surface-soft: #edf3e9;
    --text: #17251c;
    --muted: #59695e;
    --border: #d5ded1;
    --primary: #245b3a;
    --primary-hover: #19462c;
    --primary-soft: #e3eee1;
    --warning: #865513;
    --warning-background: #fff3dc;
    --danger: #932d28;
    --danger-background: #fff0ee;
    --radius: 0.875rem;
    --container: 70rem;
    --shadow: 0 1rem 2.5rem rgba(23, 37, 28, 0.07);
}

* {
    box-sizing: border-box;
    scrollbar-width: thin;
    scrollbar-color: #b7c4b3 transparent;
}

::-webkit-scrollbar {
    width: 0.625rem;
    height: 0.625rem;
}

::-webkit-scrollbar-track {
    background: transparent;
}

::-webkit-scrollbar-thumb {
    background: #b7c4b3;
    border: 0.125rem solid var(--background);
    border-radius: 999px;
}

::selection {
    color: var(--text);
    background: #d8e8d3;
}

body {
    margin: 0;
    color: var(--text);
    background: var(--background);
    font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    line-height: 1.55;
}

a {
    color: var(--primary);
    text-underline-offset: 0.18em;
}

a:focus-visible,
button:focus-visible,
input:focus-visible,
summary:focus-visible {
    outline: 0.1875rem solid var(--primary);
    outline-offset: 0.1875rem;
}

header {
    background: var(--surface);
    border-bottom: 1px solid var(--border);
}

.header-inner {
    min-height: 4.5rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
}

.brand {
    display: inline-flex;
    align-items: center;
    gap: 0.625rem;
    color: var(--text);
    font-size: 1.0625rem;
    letter-spacing: -0.01em;
    text-decoration: none;
}

.brand-mark {
    width: 1.75rem;
    height: 1.75rem;
    color: var(--primary);
}

.model-status {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin: 0;
    color: var(--muted);
    font-size: 0.875rem;
}

.status-dot {
    width: 0.5rem;
    height: 0.5rem;
    flex: 0 0 auto;
    background: var(--primary);
    border-radius: 50%;
    box-shadow: 0 0 0 0.1875rem var(--primary-soft);
}

.container {
    width: min(calc(100% - 2rem), var(--container));
    margin-inline: auto;
}

main.container {
    padding-block: 2.75rem 3rem;
}

.intro {
    max-width: 46rem;
    margin-bottom: 2rem;
}

h1,
h2,
h3,
p {
    margin-top: 0;
}

h1 {
    margin-bottom: 0.875rem;
    font-size: 2.5rem;
    line-height: 1.15;
    letter-spacing: -0.035em;
    text-wrap: balance;
}

h2 {
    margin-bottom: 0.625rem;
    font-size: 1.25rem;
    line-height: 1.3;
    letter-spacing: -0.015em;
    text-wrap: balance;
}

h3 {
    margin-bottom: 0.375rem;
    font-size: 1rem;
    line-height: 1.4;
}

p {
    margin-bottom: 1rem;
}

.workspace {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    max-width: 56rem;
    margin-inline: auto;
    align-items: start;
}

.panel,
.guidance,
.result-card {
    min-width: 0;
    border: 1px solid var(--border);
    border-radius: var(--radius);
}

.panel {
    padding: 2rem;
    background: var(--surface);
    box-shadow: var(--shadow);
}

.guidance {
    padding: 1.5rem;
    background: var(--surface-soft);
}

form {
    margin-top: 1.5rem;
}

.field {
    margin-bottom: 1.25rem;
}

label {
    display: block;
    margin-bottom: 0.5rem;
    font-size: 0.9375rem;
    font-weight: 650;
}

input[type="file"] {
    width: 100%;
    min-width: 0;
    margin: 0;
    padding: 0.5rem;
    color: var(--muted);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 0.625rem;
    font: inherit;
    font-size: 0.9375rem;
}

input[type="file"]::file-selector-button {
    margin-right: 0.75rem;
    padding: 0.5625rem 0.75rem;
    color: var(--primary);
    background: var(--primary-soft);
    border: 1px solid #c8d8c4;
    border-radius: 0.5rem;
    font: inherit;
    font-weight: 650;
    cursor: pointer;
}

input[type="file"]::file-selector-button:hover {
    background: #d7e7d4;
}

.field-help {
    margin: 0.5rem 0 0;
    color: var(--muted);
    font-size: 0.8125rem;
}

.primary-button {
    min-height: 2.75rem;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.5rem;
    padding: 0.6875rem 1rem;
    color: #ffffff;
    background: var(--primary);
    border: 1px solid var(--primary);
    border-radius: 0.625rem;
    box-shadow: 0 0.375rem 0.875rem rgba(36, 91, 58, 0.16);
    font: inherit;
    font-weight: 650;
    cursor: pointer;
    transition: background-color 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
}

.primary-button:hover {
    background: var(--primary-hover);
    border-color: var(--primary-hover);
    box-shadow: 0 0.5rem 1rem rgba(36, 91, 58, 0.2);
}

.primary-button:active {
    background: var(--primary-hover);
    box-shadow: 0 0.125rem 0.375rem rgba(36, 91, 58, 0.18);
}

.primary-button:disabled {
    color: #e5ebe3;
    background: #75857a;
    border-color: #75857a;
    box-shadow: none;
    cursor: not-allowed;
}

.button-icon {
    width: 1.125rem;
    height: 1.125rem;
    flex: 0 0 auto;
}

.privacy-note {
    margin: 1rem 0 0;
    color: var(--muted);
    font-size: 0.875rem;
}

.tip-list {
    margin: 0;
    padding: 0;
    list-style: none;
}

.tip-list li {
    padding-block: 0.75rem;
    border-top: 1px solid #d8e2d3;
}

.tip-list li:first-child {
    padding-top: 0;
    border-top: 0;
}

.tip-list li:last-child {
    padding-bottom: 0;
}

.tip-list strong {
    display: block;
    font-size: 0.9375rem;
}

.tip-list p {
    margin: 0.125rem 0 0;
    color: var(--muted);
    font-size: 0.875rem;
}

hr {
    margin-block: 1.5rem;
    border: 0;
    border-top: 1px solid #d8e2d3;
}

.class-list {
    margin: 0;
    padding-left: 1.125rem;
    font-size: 0.9375rem;
}

.class-list li + li {
    margin-top: 0.25rem;
}

.scope-note {
    margin: 1rem 0 0;
    padding-top: 1rem;
    color: var(--muted);
    border-top: 1px solid #d8e2d3;
    font-size: 0.8125rem;
    line-height: 1.5;
}

.results {
    margin-top: 1.5rem;
}

.result-card {
    padding: 1.75rem 2rem;
    background: var(--surface);
    border-top: 0.1875rem solid var(--primary);
    box-shadow: var(--shadow);
}

.result-card.is-uncertain {
    border-top-color: var(--warning);
}

.result-card.is-rejected {
    border-top-color: var(--danger);
}

.result-card.is-error {
    border-top-color: var(--danger);
}

.result-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    margin-bottom: 1.25rem;
}

.result-heading h2 {
    margin: 0;
}

.result-badge {
    display: inline-flex;
    align-items: center;
    flex: 0 0 auto;
    padding: 0.25rem 0.5625rem;
    color: var(--primary);
    background: var(--primary-soft);
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 650;
    line-height: 1.4;
}

.result-badge.is-uncertain {
    color: var(--warning);
    background: var(--warning-background);
}

.result-badge.is-rejected,
.result-badge.is-error {
    color: var(--danger);
    background: var(--danger-background);
}

.result-summary {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(10rem, 14rem);
    gap: 2rem;
    align-items: center;
    padding-bottom: 1.25rem;
    border-bottom: 1px solid var(--border);
}

.result-summary h3 {
    margin-bottom: 0.25rem;
    font-size: 1.5rem;
    line-height: 1.25;
    letter-spacing: -0.02em;
}

.result-subtitle {
    margin: 0;
    color: var(--muted);
    font-size: 0.9375rem;
}

.confidence {
    min-width: 0;
    text-align: right;
}

.confidence-label {
    margin: 0;
    color: var(--muted);
    font-size: 0.8125rem;
}

.confidence-value {
    margin: 0.25rem 0 0.5rem;
    font-size: 2rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.03em;
    line-height: 1.1;
}

progress {
    display: block;
    width: 100%;
    height: 0.5rem;
    overflow: hidden;
    appearance: none;
    background: #e2e8de;
    border: 0;
    border-radius: 999px;
}

progress::-webkit-progress-bar {
    background: #e2e8de;
    border-radius: 999px;
}

progress::-webkit-progress-value {
    background: var(--primary);
    border-radius: 999px;
}

progress::-moz-progress-bar {
    background: var(--primary);
    border-radius: 999px;
}

.is-uncertain progress::-webkit-progress-value,
.is-uncertain progress::-moz-progress-bar {
    background: var(--warning);
}

.is-rejected progress::-webkit-progress-value,
.is-rejected progress::-moz-progress-bar {
    background: var(--danger);
}

.result-message {
    max-width: 65ch;
    margin: 1rem 0 0;
    color: #3f5044;
}

details {
    margin-top: 1rem;
    padding-top: 0.875rem;
    border-top: 1px solid var(--border);
}

summary {
    width: fit-content;
    color: var(--primary);
    font-weight: 650;
    cursor: pointer;
}

.score-list {
    display: grid;
    gap: 0.75rem;
    margin: 0.875rem 0 0;
    padding: 0;
    list-style: none;
}

.score-item {
    min-width: 0;
}

.score-item > div {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 1rem;
}

.score-name {
    font-size: 0.9375rem;
    font-weight: 600;
}

.score-value {
    color: var(--muted);
    font-size: 0.875rem;
    font-variant-numeric: tabular-nums;
}

.score-bar {
    height: 0.375rem;
    margin-top: 0.375rem;
}

.result-card.is-error h3 {
    margin-top: 1rem;
    font-size: 1.125rem;
}

.result-card.is-error [role="alert"] {
    margin: 0.75rem 0;
    padding: 0.75rem 0.875rem;
    color: var(--danger);
    background: var(--danger-background);
    border: 1px solid #efc5c1;
    border-radius: 0.5rem;
}

.result-card.is-error > p:last-child {
    margin-bottom: 0;
    color: var(--muted);
    font-size: 0.875rem;
}

.disclaimer {
    margin: 0;
    padding-bottom: 2rem;
    color: var(--muted);
    font-size: 0.8125rem;
}

@media (max-width: 48rem) {
    .header-inner {
        min-height: 4.25rem;
    }

    main.container {
        padding-block: 2rem 2.5rem;
    }

    h1 {
        font-size: 2rem;
    }

    .workspace {
        grid-template-columns: minmax(0, 1fr);
    }

    .panel,
    .guidance,
    .result-card {
        padding: 1.25rem;
    }

    .result-summary {
        grid-template-columns: minmax(0, 1fr);
        gap: 1rem;
    }

    .confidence {
        text-align: left;
    }

    .confidence-value {
        font-size: 1.75rem;
    }
}

@media (max-width: 30rem) {
    .container {
        width: min(calc(100% - 1.25rem), var(--container));
    }

    .header-inner {
        gap: 0.5rem;
    }

    .brand {
        gap: 0.5rem;
        font-size: 1rem;
    }

    .brand-mark {
        width: 1.5rem;
        height: 1.5rem;
    }

    .model-status {
        gap: 0.375rem;
        font-size: 0.75rem;
    }

    h1 {
        font-size: 1.875rem;
    }

    .intro {
        margin-bottom: 1.5rem;
    }

    .primary-button {
        width: 100%;
    }

    .result-heading {
        align-items: flex-start;
        flex-direction: column;
        gap: 0.625rem;
    }
}

@media (prefers-reduced-motion: no-preference) {
    .primary-button,
    input[type="file"]::file-selector-button {
        transition: background-color 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
    }
}

@media (forced-colors: active) {
    .status-dot {
        background: CanvasText;
        box-shadow: none;
    }

    progress {
        border: 1px solid CanvasText;
    }
}

/* Photo preview, clear upload state, and loading feedback */
[hidden] {
    display: none !important;
}

.visually-hidden {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    clip-path: inset(50%);
    border: 0;
}

.upload-dropzone {
    min-height: 6rem;
    display: grid;
    place-content: center;
    gap: 0.25rem;
    margin: 0.625rem 0 0.75rem;
    padding: 1rem;
    text-align: center;
    background: #f7faf5;
    border: 1.5px dashed #9db49a;
    border-radius: 0.75rem;
    cursor: pointer;
}

.upload-dropzone:hover,
.upload-dropzone.is-dragging {
    background: var(--primary-soft);
    border-color: var(--primary);
}

.upload-title,
.upload-hint {
    display: block;
}

.upload-title {
    color: var(--primary);
    font-weight: 650;
}

.upload-hint {
    color: var(--muted);
    font-size: 0.8125rem;
    font-weight: 400;
}

.preview-panel {
    display: grid;
    grid-template-columns: minmax(0, 13rem) minmax(0, 1fr);
    align-items: center;
    gap: 1rem;
    margin-block: 1rem;
    padding: 0.75rem;
    background: #f7faf5;
    border: 1px solid var(--border);
    border-radius: 0.75rem;
}

.photo-preview {
    display: block;
    width: 100%;
    max-height: 13rem;
    object-fit: contain;
    background: #e8ede5;
    border-radius: 0.5rem;
}

.preview-meta {
    min-width: 0;
}

.selected-filename {
    overflow-wrap: anywhere;
    margin: 0 0 0.5rem;
    font-size: 0.875rem;
    font-weight: 600;
}

.text-button {
    min-height: 2.75rem;
    padding: 0.5rem 0.75rem;
    color: var(--primary);
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 0.5rem;
    font: inherit;
    font-weight: 600;
    cursor: pointer;
}

.analysis-status {
    min-height: 1.5rem;
    margin: 0.75rem 0 0;
    color: var(--muted);
    font-size: 0.875rem;
}

.button-spinner {
    width: 1rem;
    height: 1rem;
    border: 2px solid rgba(255, 255, 255, 0.45);
    border-top-color: #ffffff;
    border-radius: 50%;
    animation: plantdoc-spin 700ms linear infinite;
}

.button-spinner[hidden] {
    display: none;
}

.primary-button[aria-busy="true"] .button-icon {
    display: none;
}

.class-guide-intro {
    margin: 0 0 0.75rem;
    color: var(--muted);
    font-size: 0.8125rem;
}

.class-guide-item + .class-guide-item {
    margin-top: 0.875rem;
}

.class-guide-item strong {
    display: block;
    line-height: 1.4;
}

.class-guide-item p {
    margin: 0.2rem 0 0;
    color: var(--muted);
    font-size: 0.8125rem;
    line-height: 1.45;
}

@keyframes plantdoc-spin {
    to { transform: rotate(360deg); }
}

@media (max-width: 48rem) {
    .preview-panel {
        grid-template-columns: minmax(0, 1fr);
    }

    .photo-preview {
        max-height: 17rem;
    }
}

@media (prefers-reduced-motion: reduce) {
    .button-spinner {
        animation-duration: 1.8s;
    }
}

/* Localization focus box, label pill, and heatmap overlay */
.localization-section {
    margin-top: 1.25rem;
    padding-bottom: 1.125rem;
    border-bottom: 1px solid var(--border);
}

.localization-stage {
    display: flex;
    justify-content: center;
    padding: 0.75rem;
    background: #f7faf5;
    border: 1px solid var(--border);
    border-radius: 0.75rem;
}

.localization-frame {
    position: relative;
    display: inline-block;
    max-width: 100%;
    line-height: 0;
    border-radius: 0.5rem;
    overflow: hidden;
}

.localization-photo {
    display: block;
    max-width: 100%;
    max-height: 28rem;
    width: auto;
    height: auto;
}

.localization-heatmap {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    pointer-events: none;
    opacity: 0;
    transition: opacity 180ms ease;
}

.localization-section.show-heatmap .localization-heatmap,
.localization-section:has(.heatmap-toggle-input:checked) .localization-heatmap {
    opacity: 0.65;
}

.focus-box {
    position: absolute;
    border-radius: 0.375rem;
    pointer-events: none;
    box-sizing: border-box;
}

.focus-box.is-disease {
    border: 2.5px solid #dc2626;
    background: rgba(220, 38, 38, 0.1);
    box-shadow: 0 0 0 1.5px rgba(255, 255, 255, 0.82), inset 0 0 0 1px rgba(255, 255, 255, 0.55);
}

.focus-box.is-uncertain {
    border: 2.5px solid #b45309;
    background: rgba(180, 83, 9, 0.1);
    box-shadow: 0 0 0 1.5px rgba(255, 255, 255, 0.82), inset 0 0 0 1px rgba(255, 255, 255, 0.55);
}

.focus-box-label {
    position: absolute;
    left: -2px;
    bottom: calc(100% + 0.25rem);
    width: max-content;
    max-width: min(19rem, 72vw);
    padding: 0.22rem 0.52rem;
    color: #ffffff;
    background: #dc2626;
    border-radius: 0.375rem;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.28);
    font-size: 0.78125rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    line-height: 1.25;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.focus-box.is-uncertain .focus-box-label {
    background: #b45309;
}

.focus-box-label.is-inside {
    bottom: auto;
    top: 0.3rem;
    left: 0.3rem;
}

.focus-box-label.is-right {
    left: auto;
    right: -2px;
}

.focus-box-label.is-inside.is-right {
    right: 0.3rem;
}

.healthy-photo-badge {
    position: absolute;
    top: 0.625rem;
    left: 0.625rem;
    padding: 0.28rem 0.625rem;
    color: #ffffff;
    background: rgba(36, 91, 58, 0.92);
    border-radius: 999px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
    font-size: 0.8125rem;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
    line-height: 1.3;
}

.localization-toolbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    margin-top: 0.75rem;
}

.heatmap-toggle {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    margin: 0;
    color: var(--text);
    font-size: 0.875rem;
    font-weight: 600;
    cursor: pointer;
}

.heatmap-toggle-input {
    width: 1rem;
    height: 1rem;
    accent-color: var(--primary);
    cursor: pointer;
}

.localization-note {
    margin: 0.625rem 0 0;
    color: var(--muted);
    font-size: 0.8125rem;
    line-height: 1.45;
}

@media (max-width: 30rem) {
    .focus-box-label {
        font-size: 0.72rem;
        padding: 0.18rem 0.42rem;
    }
}

/* Site navigation links & model comparison dashboard */
.site-nav {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 1.125rem;
}

.nav-links {
    display: inline-flex;
    align-items: center;
    gap: 0.375rem;
}

.nav-link {
    padding: 0.375rem 0.75rem;
    color: var(--muted);
    border-radius: 999px;
    font-size: 0.875rem;
    font-weight: 600;
    text-decoration: none;
    transition: background-color 150ms ease, color 150ms ease;
}

.nav-link:hover {
    color: var(--primary);
    background: var(--primary-soft);
}

.nav-link.is-active {
    color: var(--primary);
    background: var(--primary-soft);
}

.intro-copy {
    color: var(--muted);
    margin-bottom: 0;
}

.kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 1rem;
    margin-bottom: 1.5rem;
}

.kpi-card {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    padding: 1.125rem 1.25rem;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    box-shadow: var(--shadow);
}

.kpi-label {
    color: var(--muted);
    font-size: 0.8125rem;
    font-weight: 600;
}

.kpi-value {
    color: var(--primary);
    font-size: 1.375rem;
    font-weight: 750;
    line-height: 1.2;
    font-variant-numeric: tabular-nums;
}

.kpi-sub {
    color: var(--muted);
    font-size: 0.78125rem;
}

.chart-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1.25rem;
    margin-bottom: 1.25rem;
}

.chart-card {
    padding: 1.5rem;
}

.chart-caption {
    color: var(--muted);
    font-size: 0.875rem;
    margin-bottom: 1rem;
}

.svg-chart {
    display: block;
    width: 100%;
    height: auto;
    font-family: inherit;
}

.matrix-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.75rem;
    align-items: start;
}

.matrix-box h3 {
    margin: 0 0 0.25rem;
    font-size: 0.875rem;
    text-align: center;
}

.comparison-section {
    margin-top: 1.25rem;
}

.findings-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem;
    margin-top: 1rem;
}

.finding-card {
    padding: 1rem 1.125rem;
    background: #f7faf5;
    border: 1px solid var(--border);
    border-radius: 0.75rem;
}

.finding-card p {
    margin-bottom: 0.5rem;
    font-size: 0.875rem;
    color: #2c3c32;
}

.finding-card p:last-child {
    margin-bottom: 0;
}

.table-wrap {
    overflow-x: auto;
    margin-top: 0.75rem;
}

table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
}

th,
td {
    padding: 0.65rem 0.75rem;
    text-align: left;
    border-bottom: 1px solid var(--border);
}

th {
    color: var(--muted);
    font-size: 0.8125rem;
    font-weight: 650;
}

@media (max-width: 60rem) {
    .kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .chart-grid,
    .findings-grid {
        grid-template-columns: minmax(0, 1fr);
    }

    .matrix-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}

@media (max-width: 36rem) {
    .header-inner {
        flex-direction: column;
        align-items: flex-start;
        padding-block: 0.75rem;
    }

    .kpi-grid,
    .matrix-grid {
        grid-template-columns: minmax(0, 1fr);
    }
}
"""
