document.addEventListener('input', (event) => {
    if (event.target.id === 'markdown-input') {
        event.target.dataset.editedBeforeInit = 'true';
    }
}, {capture: true});
