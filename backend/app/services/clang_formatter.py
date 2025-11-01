# app/services/clang_formatter.py

import subprocess
import tempfile
import os

CLANG_LANGS = {
    "c": ".c",
    "cpp": ".cpp"
}

def format_clang(code: str, language: str):
    extension = CLANG_LANGS.get(language)
    if not extension:
        return None  # Router will know this isn't clang's job

    with tempfile.NamedTemporaryFile(delete=False, suffix=extension, mode="w") as tmp:
        tmp.write(code)
        tmp.flush()

    try:
        result = subprocess.run(
            ["clang-format", tmp.name],
            capture_output=True,
            text=True,
        )
        return result.stdout.strip() if result.stdout else code
    except Exception as e:
        return code  # fallback
    finally:
        os.remove(tmp.name)
