"""Check that initialization preserves edits made before the module loads."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

NODE = shutil.which("node")
STATIC_JS = Path(__file__).resolve().parents[1] / "static/js"
SETTINGS = STATIC_JS / "settings.js"
STARTUP = STATIC_JS / "editor-startup.js"


@pytest.mark.skipif(
    NODE is None, reason="Node.js is required for client startup checks"
)
@pytest.mark.parametrize(
    ("initial", "saved", "edited", "expected", "stored"),
    [
        ("default", "saved", False, "saved", "saved"),
        ("early edit", "saved", True, "early edit", "early edit"),
        ("", "saved", True, "", ""),
        ("early edit", None, True, "early edit", "early edit"),
        ("default", "saved", True, "default", "default"),
        ("browser restored", "saved", False, "browser restored", "browser restored"),
    ],
)
def test_editor_startup_preserves_early_input(initial, saved, edited, expected, stored):
    script = r"""
        import {readFile} from 'node:fs/promises';
        import {runInThisContext} from 'node:vm';
        const [path, startup, initial, saved, edited] = JSON.parse(process.argv[1]);
        const input = {id: 'markdown-input', value: initial, defaultValue: 'default', dataset: {}, addEventListener() {}};
        const form = {addEventListener() {}};
        const elements = {'markdown-input': input, 'settings-form': form};
        let onEarlyInput;
        globalThis.document = {
            getElementById: id => elements[id] || {},
            addEventListener(name, callback) { if (name === 'input') onEarlyInput = callback; },
        };
        runInThisContext(await readFile(startup, 'utf8'));
        if (edited) onEarlyInput({target: input});
        let storage = saved;
        globalThis.localStorage = {
            getItem() { return storage; },
            setItem(key, value) { storage = value; },
        };
        const source = await readFile(path, 'utf8');
        await import(`data:text/javascript;base64,${Buffer.from(source).toString('base64')}`);
        console.log(JSON.stringify({value: input.value, stored: storage}));
    """
    result = subprocess.run(
        [
            NODE,
            "--input-type=module",
            "-e",
            script,
            json.dumps([str(SETTINGS), str(STARTUP), initial, saved, edited]),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == {"value": expected, "stored": stored}
