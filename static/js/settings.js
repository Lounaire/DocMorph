const form = document.getElementById('settings-form');
const select = document.getElementById('theme-select');
const gallery = document.getElementById('theme-gallery');
const input = document.getElementById('markdown-input');
const documentView = document.getElementById('preview-output');
const markdownKey = 'docmorph:v1:markdown';
const settingsKey = 'docmorph:v1:settings';
let themes = [];

function readStorage(key) {
    try { return localStorage.getItem(key); } catch { return null; }
}
function writeStorage(key, value) {
    try { localStorage.setItem(key, value); } catch { /* Continue without storage. */ }
}
function options() {
    const f = form.elements;
    return {
        page_size: f.page_size.value, orientation: f.orientation.value,
        margins: {top: Number(f.margin_top.value), right: Number(f.margin_right.value), bottom: Number(f.margin_bottom.value), left: Number(f.margin_left.value)},
        font_family: f.font_family.value, font_size_pt: Number(f.font_size_pt.value),
        line_height: Number(f.line_height.value), theme: f.theme.value,
        toc: f.toc.checked, page_numbers: f.page_numbers.checked,
        header_text: f.header_text.value, footer_text: f.footer_text.value,
        title: f.title.value, author: f.author.value,
    };
}
export function getOptions() { return options(); }
export function validSettings() { return form.checkValidity(); }
export function reportSettings() { form.reportValidity(); }
function restore(saved) {
    if (!saved || typeof saved !== 'object') return;
    for (const [name, value] of Object.entries(saved)) {
        if (name === 'margins' && value && typeof value === 'object') {
            for (const [side, margin] of Object.entries(value)) {
                const field = form.elements.namedItem(`margin_${side}`);
                if (field) field.value = margin;
            }
        } else {
            const field = form.elements.namedItem(name);
            if (field && field.type === 'checkbox') field.checked = Boolean(value);
            else if (field) field.value = value;
        }
    }
}
function update(save = true) {
    if (!validSettings()) { document.dispatchEvent(new Event('docmorph:settings')); return; }
    const value = options();
    if (!themes.some(theme => theme.id === value.theme)) return;
    document.getElementById('theme-stylesheet').href = themes.find(theme => theme.id === value.theme).css_url;
    const fonts = {sans: '"DejaVu Sans", sans-serif', serif: '"DejaVu Serif", serif', mono: '"DejaVu Sans Mono", monospace'};
    const header = document.getElementById('preview-header');
    const footer = document.getElementById('preview-footer');
    header.textContent = value.header_text;
    header.hidden = !value.header_text;
    footer.textContent = [value.footer_text, value.page_numbers ? 'Номера страниц — в PDF' : ''].filter(Boolean).join(' · ');
    footer.hidden = !footer.textContent;
    documentView.style.fontFamily = fonts[value.font_family];
    documentView.style.fontSize = `${value.font_size_pt}pt`;
    documentView.style.lineHeight = value.line_height;
    gallery.querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.theme === value.theme)));
    if (save) writeStorage(settingsKey, JSON.stringify(value));
    document.dispatchEvent(new Event('docmorph:settings'));
}
form.addEventListener('input', () => update());
form.addEventListener('change', () => update());
form.addEventListener('reset', () => { setTimeout(() => { select.value = 'paper'; update(); }, 0); });

export async function initializeSettings() {
    try {
        const response = await fetch('/api/themes');
        if (!response.ok) throw new Error('Не удалось загрузить темы');
        themes = (await response.json()).themes;
        themes.forEach(theme => {
            const option = document.createElement('option');
            option.value = theme.id; option.textContent = theme.name; select.append(option);
            const button = document.createElement('button');
            button.type = 'button'; button.dataset.theme = theme.id;
            button.style.borderLeft = `6px solid ${theme.accent}`;
            const title = document.createElement('strong'); title.textContent = theme.name;
            const description = document.createElement('span'); description.textContent = theme.description;
            button.append(title, description);
            button.addEventListener('click', () => { select.value = theme.id; update(); });
            gallery.append(button);
        });
        try { restore(JSON.parse(readStorage(settingsKey) || 'null')); } catch { /* Ignore damaged saved settings. */ }
        if (!themes.some(theme => theme.id === select.value)) select.value = 'paper';
        if (!form.checkValidity()) form.reset();
        update(false);
    } catch (error) {
        document.dispatchEvent(new CustomEvent('docmorph:error', {detail: error.message}));
    }
}
const savedMarkdown = readStorage(markdownKey);
const editedBeforeInit = input.dataset.editedBeforeInit === 'true' || input.value !== input.defaultValue;
if (editedBeforeInit) {
    writeStorage(markdownKey, input.value);
} else if (savedMarkdown !== null) {
    input.value = savedMarkdown;
}
input.addEventListener('input', () => writeStorage(markdownKey, input.value));
