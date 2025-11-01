import subprocess
import tempfile
import os


def format_python(code: str) -> str:
    """Formats Python code using YAPF."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".py", mode="w") as tmp:
        tmp.write(code)
        tmp.flush()

    try:
        result = subprocess.run(
            ["yapf", tmp.name],
            capture_output=True,
            text=True,
        )

        # YAPF returns formatted code in stdout
        if result.stdout and result.returncode == 0:
            return result.stdout

        return code  # In case YAPF fails
    finally:
        os.remove(tmp.name)
