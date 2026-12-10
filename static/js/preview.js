import {request} from './api.js';
import {getOptions, validSettings, reportSettings, initializeSettings} from './settings.js';

const input = document.getElementById('markdown-input');
const output = document.getElementById('preview-output');
const status = document.getElementById('preview-status');
const download = document.getElementById('download-pdf');
const toast = document.getElementById('toast');
const flowButton = document.getElementById('preview-flow');
const pagesButton = document.getElementById('preview-pages');
const pdfContainer = document.getElementById('preview-pdf-container');
const pdfFrame = document.getElementById('preview-pdf');
const pdfLink = document.getElementById('preview-pdf-link');
const previewHeader = document.getElementById('preview-header');
const previewFooter = document.getElementById('preview-footer');
pdfjsLib.GlobalWorkerOptions.workerSrc = '/static/vendor/pdf.worker.min.js';
let timer, controller, toastTimer, pdfUrl, pdfDocument, pageObserver;
let mode = 'flow';
let zoom = 100;
let generation = 0;

function clearPdf() {
    pageObserver?.disconnect();
    pageObserver = null;
    pdfDocument?.destroy();
    pdfDocument = null;
    pdfFrame.replaceChildren();
    pdfLink.removeAttribute('href');
    if (pdfUrl) URL.revokeObjectURL(pdfUrl);
    pdfUrl = null;
}
function showMode() {
    const pages = mode === 'pages';
    flowButton.setAttribute('aria-pressed', String(!pages));
    pagesButton.setAttribute('aria-pressed', String(pages));
    output.hidden = pages;
    previewHeader.classList.toggle('mode-hidden', pages);
    previewFooter.classList.toggle('mode-hidden', pages);
    pdfContainer.hidden = !pages;
}
flowButton.addEventListener('click', () => {
    if (mode === 'flow') return;
    mode = 'flow';
    clearPdf();
    output.replaceChildren();
    showMode();
    schedulePreview();
});
pagesButton.addEventListener('click', () => {
    if (mode === 'pages') return;
    mode = 'pages';
    showMode();
    schedulePreview();
});
window.addEventListener('pagehide', clearPdf);
window.addEventListener('pageshow', event => { if (event.persisted) schedulePreview(); });
function setZoom(value) {
    zoom = Math.max(100, Math.min(250, value));
    pdfFrame.style.setProperty('--pdf-zoom', `${zoom}%`);
    document.getElementById('pdf-zoom-value').textContent = `${zoom}%`;
    document.getElementById('pdf-zoom-out').disabled = zoom === 100;
    document.getElementById('pdf-zoom-in').disabled = zoom === 250;
}
document.getElementById('pdf-zoom-out').addEventListener('click', () => setZoom(zoom - 25));
document.getElementById('pdf-zoom-in').addEventListener('click', () => setZoom(zoom + 25));
setZoom(100);
function showError(message) {
    toast.textContent = message;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, 5000);
}
document.addEventListener('docmorph:error', event => showError(event.detail));
async function displayPages(pdf, current) {
    const observer = new IntersectionObserver(entries => {
        for (const entry of entries) {
            if (!entry.isIntersecting) continue;
            observer.unobserve(entry.target);
            renderPage(pdf, Number(entry.target.dataset.page), entry.target, current);
        }
    }, {root: pdfFrame, rootMargin: '400px'});
    pageObserver = observer;
    for (let number = 1; number <= pdf.numPages; number++) {
        if (current !== generation) return;
        const page = await pdf.getPage(number);
        if (current !== generation) return;
        const viewport = page.getViewport({scale: 1});
        const wrapper = document.createElement('section');
        wrapper.className = 'pdf-page';
        wrapper.dataset.page = number;
        wrapper.setAttribute('aria-label', `Страница ${number} из ${pdf.numPages}`);
        const canvas = document.createElement('canvas');
        canvas.style.aspectRatio = `${viewport.width} / ${viewport.height}`;
        canvas.setAttribute('aria-hidden', 'true');
        wrapper.append(canvas);
        pdfFrame.append(wrapper);
        observer.observe(wrapper);
    }
}
async function renderPage(pdf, number, wrapper, current) {
    try {
        const page = await pdf.getPage(number);
        if (current !== generation) return;
        const base = page.getViewport({scale: 1});
        const viewport = page.getViewport({scale: Math.min(2, 900 / base.width)});
        const canvas = wrapper.querySelector('canvas');
        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);
        await page.render({canvasContext: canvas.getContext('2d'), viewport}).promise;
    } catch (error) {
        if (current === generation) showError('Не удалось показать страницу PDF');
    }
}

async function preview() {
    controller?.abort();
    controller = new AbortController();
    const signal = controller.signal;
    const current = ++generation;
    if (!input.value.trim()) { output.replaceChildren(); clearPdf(); status.textContent = ''; return; }
    if (!validSettings()) { clearPdf(); status.textContent = 'Проверьте настройки'; return; }
    const selectedMode = mode;
    if (selectedMode === 'pages') clearPdf();
    status.textContent = selectedMode === 'pages' ? 'Подготовка страниц PDF…' : 'Рендер…';
    try {
        if (selectedMode === 'pages') {
            const response = await request('/api/convert', input.value, getOptions(), signal);
            const blob = await response.blob();
            if (signal.aborted || current !== generation || mode !== selectedMode) return;
            const bytes = await blob.arrayBuffer();
            if (signal.aborted || current !== generation || mode !== selectedMode) return;
            const loaded = await pdfjsLib.getDocument({data: bytes, isEvalSupported: false}).promise;
            if (signal.aborted || current !== generation || mode !== selectedMode) { loaded.destroy(); return; }
            pdfDocument = loaded;
            pdfUrl = URL.createObjectURL(blob);
            pdfLink.href = pdfUrl;
            await displayPages(loaded, current);
            if (!signal.aborted && current === generation) status.textContent = '';
        } else {
            const response = await request('/api/preview', input.value, getOptions(), signal);
            const result = await response.json();
            if (signal.aborted || current !== generation || mode !== selectedMode) return;
            output.innerHTML = DOMPurify.sanitize(result.toc_html + result.html);
            document.getElementById('highlight-css').textContent = result.css;
            status.textContent = result.warnings.join(' ');
        }
    } catch (error) {
        if (error.name !== 'AbortError' && current === generation) { status.textContent = ''; showError(error.message); }
    }
}
function schedulePreview() {
    clearTimeout(timer);
    controller?.abort();
    generation++;
    if (mode === 'pages') clearPdf();
    timer = setTimeout(preview, mode === 'pages' ? 2000 : 250);
}
input.addEventListener('input', schedulePreview);
document.addEventListener('docmorph:settings', schedulePreview);
async function downloadPdf() {
    if (!validSettings()) { showError('Проверьте настройки документа'); reportSettings(); return; }
    download.disabled = true;
    download.textContent = 'Подготовка…';
    try {
        const response = await request('/api/convert', input.value, getOptions());
        const blob = await response.blob();
        const disposition = response.headers.get('Content-Disposition') || '';
        const encoded = disposition.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
        const name = encoded ? decodeURIComponent(encoded) : 'document.pdf';
        saveBlob(blob, name);
    } catch (error) { showError(error.message); }
    finally { download.disabled = false; download.textContent = 'Скачать PDF'; }
}
function saveBlob(blob, name) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a'); link.href = url; link.download = name; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
download.addEventListener('click', downloadPdf);
document.addEventListener('keydown', event => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 's') { event.preventDefault(); downloadPdf(); }
    if ((event.metaKey || event.ctrlKey) && event.key === 'Enter') { event.preventDefault(); clearTimeout(timer); preview(); }
});
const fileInput = document.getElementById('file-input');
document.getElementById('open-md').addEventListener('click', () => fileInput.click());
function loadFile(file) {
    if (!file || !/\.(md|markdown)$/i.test(file.name)) { showError('Выберите файл .md'); return; }
    const reader = new FileReader();
    reader.onload = () => { input.value = String(reader.result); input.dispatchEvent(new Event('input')); };
    reader.onerror = () => showError('Не удалось прочитать файл');
    reader.readAsText(file);
}
fileInput.addEventListener('change', () => { loadFile(fileInput.files[0]); fileInput.value = ''; });
input.addEventListener('dragover', event => {
    if (event.dataTransfer.types.includes('Files')) event.preventDefault();
});
input.addEventListener('drop', event => {
    const file = event.dataTransfer.files[0];
    if (!file) return;
    event.preventDefault();
    loadFile(file);
});
document.getElementById('export-md').addEventListener('click', () => saveBlob(new Blob([input.value], {type: 'text/markdown;charset=utf-8'}), 'document.md'));
document.getElementById('clear-md').addEventListener('click', () => { input.value = ''; input.dispatchEvent(new Event('input')); input.focus(); });
await initializeSettings();
