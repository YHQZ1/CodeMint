import subprocess
import tempfile
import os

PRETTIER_LANGS = {
    "javascript": ".js",
    "js": ".js",
    "typescript": ".ts",
    "ts": ".ts",
    "html": ".html",
    "css": ".css",
    "json": ".json"
}

def format_prettier(code: str, language: str):
    extension = PRETTIER_LANGS.get(language)
    if not extension:
        return None

    with tempfile.NamedTemporaryFile(delete=False, suffix=extension, mode="w") as tmp:
        tmp.write(code)
        tmp.flush()

    try:
        result = subprocess.run(
            ["prettier", tmp.name],
            capture_output=True,
            text=True,
        )
        return result.stdout if result.stdout else code
    finally:
        os.remove(tmp.name)
