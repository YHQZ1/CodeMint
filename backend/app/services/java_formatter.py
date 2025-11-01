# app/services/java_formatter.py

import subprocess
import tempfile
import os

def format_java(code: str):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".java", mode="w") as tmp:
        tmp.write(code)
        tmp.flush()

    try:
        result = subprocess.run(
            ["google-java-format", tmp.name],
            capture_output=True,
            text=True,
        )
        return result.stdout.strip() if result.stdout else code
    except Exception:
        return code
    finally:
        os.remove(tmp.name)
