from fastapi import APIRouter, HTTPException
import logging
import re
from app.models.format_request import FormatRequest, Language
from app.services.python_formatter import format_python
from app.services.prettier_formatter import format_prettier
from app.services.clang_formatter import format_clang
from app.services.java_formatter import format_java

router = APIRouter()
logger = logging.getLogger(__name__)

LANGUAGE_HANDLERS = {
    Language.PYTHON: "python",
    Language.JAVASCRIPT: "javascript", 
    Language.TYPESCRIPT: "typescript",
    Language.HTML: "html",
    Language.CSS: "css",
    Language.JSON: "json",
    Language.C: "c",
    Language.CPP: "cpp",
    Language.JAVA: "java"
}

def _detect_language_backend(code: str) -> str:
    """Basic language detection on backend side"""
    clean_code = code.strip()
    
    if not clean_code:
        return "unknown"
    
    # JSON detection
    if (clean_code.startswith('{') or clean_code.startswith('[')) and '"' in clean_code:
        try:
            import json
            json.loads(clean_code)
            return "json"
        except:
            pass
    
    # JavaScript/TypeScript detection
    if 'function' in clean_code or 'const ' in clean_code or 'let ' in clean_code or 'var ' in clean_code:
        if 'interface ' in clean_code or 'type ' in clean_code or ': string' in clean_code or ': number' in clean_code:
            return "typescript"
        return "javascript"
    
    # React detection
    if 'useState' in clean_code or 'React.' in clean_code or 'import React' in clean_code:
        return "typescript"
    
    # HTML detection
    if clean_code.startswith('<!DOCTYPE') or clean_code.startswith('<html') or ('<' in clean_code and '</' in clean_code):
        return "html"
    
    # C/C++ detection
    if '#include' in clean_code:
        if 'std::' in clean_code or 'cout' in clean_code or 'using namespace' in clean_code:
            return "cpp"
        return "c"
    
    # Java detection
    if 'public class' in clean_code or 'import java.' in clean_code:
        return "java"
    
    # Python detection
    if 'def ' in clean_code or 'import ' in clean_code or 'print(' in clean_code:
        return "python"
    
    # CSS detection
    if '{' in clean_code and '}' in clean_code and (':' in clean_code or re.search(r'[.#][a-zA-Z][^{]*\{', clean_code)):
        return "css"
    
    return "unknown"

def _validate_language_match(code: str, selected_language: Language) -> bool:
    """Validate that the selected language matches the code content"""
    detected_lang = _detect_language_backend(code)
    
    # Map our detection to Language enum values
    detection_map = {
        "python": Language.PYTHON,
        "javascript": Language.JAVASCRIPT,
        "typescript": Language.TYPESCRIPT,
        "html": Language.HTML,
        "css": Language.CSS,
        "json": Language.JSON,
        "c": Language.C,
        "cpp": Language.CPP,
        "java": Language.JAVA
    }
    
    detected_enum = detection_map.get(detected_lang)
    
    # If we can't detect or it matches, allow formatting
    if detected_enum is None or detected_enum == selected_language:
        return True
    
    # Special cases where we allow formatting
    if selected_language == Language.TYPESCRIPT and detected_enum == Language.JAVASCRIPT:
        return True  # TypeScript can format JavaScript
    if selected_language == Language.CPP and detected_enum == Language.C:
        return True  # C++ can format C
    
    return False

@router.post("/format")
async def format_code(request: FormatRequest):
    try:
        if not request.code or not request.code.strip():
            raise HTTPException(status_code=400, detail="Code cannot be empty")
        
        code = request.code.strip()
        language = request.language
        
        logger.info(f"Formatting request for language: {language}")
        
        if language not in LANGUAGE_HANDLERS:
            raise HTTPException(status_code=400, detail=f"Unsupported language '{language}'")

        # Validate language matches code content
        if not _validate_language_match(code, language):
            detected_lang = _detect_language_backend(code)
            raise HTTPException(
                status_code=400, 
                detail=f"Code appears to be {detected_lang.upper()}, but {language.value.upper()} is selected. Please select the correct language."
            )

        formatted_code = None
        error_message = None
        warning_message = None

        if language == Language.PYTHON:
            formatted_code, error_message = format_python(code)
        elif language == Language.JAVA:
            formatted_code, error_message = format_java(code)
        elif language in [Language.JAVASCRIPT, Language.TYPESCRIPT, Language.HTML, Language.CSS, Language.JSON]:
            formatted_code, error_message = format_prettier(code, language.value)
            if error_message and "Used" in error_message and "formatting" in error_message:
                warning_message = error_message
                error_message = None
        elif language in [Language.C, Language.CPP]:
            formatted_code, error_message = format_clang(code, language.value)

        if error_message:
            raise HTTPException(status_code=400, detail=error_message)

        if formatted_code is None:
            raise HTTPException(status_code=500, detail="Formatter service unavailable")

        response = {"formattedCode": formatted_code}
        if warning_message:
            response["warning"] = warning_message
        elif formatted_code.strip() == code.strip():
            response["warning"] = "No formatting changes applied"

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/supported-languages")
async def get_supported_languages():
    return {
        "supported_languages": list(LANGUAGE_HANDLERS.keys()),
        "language_mapping": {k: v for k, v in LANGUAGE_HANDLERS.items()}
    }