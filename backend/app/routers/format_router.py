from fastapi import APIRouter, HTTPException
from app.models.format_request import FormatRequest
from app.services.python_formatter import format_python
from app.services.prettier_formatter import format_prettier
from app.services.clang_formatter import format_clang
from app.services.java_formatter import format_java

router = APIRouter()

@router.post("/format")
async def format_code(request: FormatRequest):
    lang = request.language.lower()
    code = request.code.strip()

    if not code:
        raise HTTPException(status_code=400, detail="Code cannot be empty.")

    # --- Python Formatter ---
    if lang in ["python", "py"]:
        formatted = format_python(code)
        if formatted and formatted.strip() != code:
            return {"formattedCode": formatted}
        raise HTTPException(status_code=400, detail="Invalid or unformatted Python code.")

    # --- Prettier (JS, TS, HTML, CSS, JSON) ---
    prettier_result = format_prettier(code, lang)
    if prettier_result is not None:
        if prettier_result.strip() != code:
            return {"formattedCode": prettier_result}
        raise HTTPException(status_code=400, detail=f"No formatting applied — check your {lang} syntax.")

    # --- Java Formatter ---
    if lang == "java":
        formatted = format_java(code)
        if formatted and formatted.strip() != code:
            return {"formattedCode": formatted}
        raise HTTPException(status_code=400, detail="Invalid Java code or no formatting changes.")

    # --- C/C++ Formatter ---
    clang_result = format_clang(code, lang)
    if clang_result is not None:
        if clang_result.strip() != code:
            return {"formattedCode": clang_result}
        raise HTTPException(status_code=400, detail="Invalid C/C++ code or no formatting changes.")

    # Unsupported language
    raise HTTPException(
        status_code=400,
        detail=f"Unsupported language '{lang}'. Supported: c, cpp, java, python, js, ts, html, css, json."
    )
