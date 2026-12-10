import './preview.js';

const sidebars = [
    [document.getElementById('left-sidebar'), document.getElementById('toggle-left-sidebar')],
    [document.getElementById('right-sidebar'), document.getElementById('toggle-right-sidebar')],
];
const scrim = document.querySelector('.sidebar-scrim');
let activeButton = null;

function setSidebar(openSidebar, restoreFocus = false) {
    sidebars.forEach(([sidebar, button]) => {
        const open = sidebar === openSidebar;
        sidebar.classList.toggle('is-open', open);
        sidebar.inert = !open;
        sidebar.setAttribute('aria-hidden', String(!open));
        button.classList.toggle('is-active', open);
        button.setAttribute('aria-expanded', String(open));
    });
    scrim.hidden = !openSidebar;
    if (openSidebar) {
        activeButton = sidebars.find(([sidebar]) => sidebar === openSidebar)[1];
        openSidebar.setAttribute('tabindex', '-1');
        openSidebar.focus();
    } else if (restoreFocus && activeButton) {
        activeButton.focus();
        activeButton = null;
    }
}

sidebars.forEach(([sidebar, button]) => {
    button.addEventListener('click', () => {
        setSidebar(sidebar.classList.contains('is-open') ? null : sidebar, true);
    });
});
scrim.addEventListener('click', () => setSidebar(null, true));
document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !scrim.hidden) setSidebar(null, true);
});

const tabs = [document.getElementById('editor-tab'), document.getElementById('preview-tab')];
function selectTab(selected) {
    tabs.forEach((tab) => {
        const active = tab === selected;
        tab.setAttribute('aria-selected', String(active));
        tab.tabIndex = active ? 0 : -1;
        document.getElementById(tab.getAttribute('aria-controls')).classList.toggle('mobile-hidden', !active);
    });
}
tabs.forEach((tab) => {
    tab.addEventListener('click', () => selectTab(tab));
    tab.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
            event.preventDefault();
            const next = tabs[1 - tabs.indexOf(tab)];
            selectTab(next);
            next.focus();
        }
    });
});
selectTab(tabs[0]);
