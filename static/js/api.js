export async function request(path, markdown, options, signal) {
    const response = await fetch(path, {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({markdown, options}), signal,
    });
    if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.error?.message || 'Не удалось обработать документ');
    }
    return response;
}
