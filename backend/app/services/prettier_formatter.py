import subprocess
import tempfile
import os
import logging
import json
import re
from typing import Optional, Tuple, Dict

logger = logging.getLogger(__name__)

PRETTIER_SUPPORTED_LANGS: Dict[str, str] = {
    "javascript": ".js",
    "typescript": ".ts", 
    "html": ".html",
    "css": ".css",
    "json": ".json"
}

def format_prettier(code: str, language: str) -> Tuple[Optional[str], Optional[str]]:
    if not code or not code.strip():
        return None, "Code cannot be empty"
    
    if language not in PRETTIER_SUPPORTED_LANGS:
        return None, f"Unsupported language for Prettier: {language}"
    
    if language == "typescript":
        return _format_typescript_with_fallback(code)
    
    return _format_with_prettier(code, language)

def _format_typescript_with_fallback(code: str) -> Tuple[Optional[str], Optional[str]]:
    logger.info("Attempting TypeScript formatting with Prettier")
    prettier_result, prettier_error = _format_with_prettier(code, "typescript")
    
    if prettier_error:
        logger.warning(f"Prettier failed for TypeScript: {prettier_error}")
        logger.info("Using advanced TypeScript fallback formatter")
        try:
            formatted_code = _format_typescript_advanced(code)
            return formatted_code, "Used advanced TypeScript formatting (Prettier failed)"
        except Exception as e:
            logger.error(f"Advanced TypeScript fallback also failed: {str(e)}")
            logger.info("Using basic TypeScript fallback")
            try:
                formatted_code = _format_typescript_basic(code)
                return formatted_code, "Used basic TypeScript formatting"
            except Exception as e2:
                logger.error(f"All TypeScript formatters failed: {str(e2)}")
                return code, f"All formatting attempts failed: {prettier_error}"
    
    return prettier_result, prettier_error

def _format_with_prettier(code: str, language: str) -> Tuple[Optional[str], Optional[str]]:
    temp_file = None
    
    try:
        extension = PRETTIER_SUPPORTED_LANGS[language]
        with tempfile.NamedTemporaryFile(
            delete=False, 
            suffix=extension, 
            mode="w", 
            encoding='utf-8'
        ) as tmp:
            temp_file = tmp.name
            tmp.write(code)
            tmp.flush()
        
        if not _is_prettier_available():
            logger.warning("Prettier not found in system PATH")
            return code, "Prettier formatter not available"
        
        result = subprocess.run(
            ["prettier", "--stdin-filepath", temp_file],
            input=code,
            capture_output=True,
            text=True,
            timeout=30,
            encoding='utf-8'
        )
        
        if result.returncode != 0:
            error_msg = _parse_prettier_error(result.stderr, language)
            logger.error(f"Prettier failed for {language}: {error_msg}")
            return code, f"Formatting failed: {error_msg}"
        
        if not result.stdout or not result.stdout.strip():
            logger.warning("Prettier returned empty output")
            return code, "Formatter returned empty output"
        
        formatted_code = result.stdout.strip()
        
        if formatted_code == code.strip():
            logger.info(f"No formatting changes for {language}")
            return formatted_code, None
        
        logger.info(f"Successfully formatted {language} code with Prettier")
        return formatted_code, None
        
    except subprocess.TimeoutExpired:
        logger.error("Prettier timed out")
        return code, "Formatting timed out"
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        return code, f"Internal error: {str(e)}"
    finally:
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file: {str(e)}")

def _format_typescript_advanced(code: str) -> str:
    lines = code.split('\n')
    formatted_lines = []
    indent_level = 0
    in_jsx = False
    in_template_string = False
    in_comment = False
    
    for i, line in enumerate(lines):
        original_line = line
        stripped = line.strip()
        
        if not stripped:
            formatted_lines.append('')
            continue
        
        if '/*' in line and '*/' not in line:
            in_comment = True
        if '*/' in line:
            in_comment = False
        
        if '`' in line and not in_template_string and not in_comment:
            in_template_string = True
        elif '`' in line and in_template_string and not in_comment:
            in_template_string = False
        
        jsx_open = re.search(r'<([A-Z][A-Za-z0-9]*|/[A-Z][A-Za-z0-9]*)\s*[^>]*>', stripped)
        jsx_self_close = '/>' in stripped
        
        if jsx_open and not in_template_string and not in_comment:
            tag_name = jsx_open.group(1)
            if tag_name.startswith('/'):
                in_jsx = False
            elif not jsx_self_close:
                in_jsx = True
        
        close_braces = stripped.startswith(('}', ']', ')'))
        if close_braces and not in_template_string and not in_comment:
            indent_level = max(0, indent_level - 1)
        
        if stripped.startswith('</') and not in_template_string and not in_comment:
            indent_level = max(0, indent_level - 1)
        
        current_indent = '  ' * indent_level
        formatted_line = current_indent + stripped
        formatted_lines.append(formatted_line)
        
        open_braces = stripped.endswith(('{', '[', '('))
        if open_braces and not in_template_string and not in_comment:
            indent_level += 1
        
        if jsx_open and not stripped.startswith('</') and not jsx_self_close and not in_template_string and not in_comment:
            indent_level += 1
        
        if stripped.endswith('>') and not stripped.startswith('</') and not jsx_self_close and not in_template_string and not in_comment:
            if any(x in stripped for x in ['=', 'const', 'let', 'var', 'function', 'interface', 'type']):
                pass
            else:
                indent_level += 1
    
    result = '\n'.join(formatted_lines)
    
    result = re.sub(r'\n\s*\n\s*\n', '\n\n', result)
    
    result = re.sub(r'{\s*\n\s*', '{\n', result)
    result = re.sub(r'\n\s*\n\s*}', '\n}', result)
    
    return result

def _format_typescript_basic(code: str) -> str:
    lines = code.split('\n')
    formatted_lines = []
    indent_level = 0
    
    for line in lines:
        stripped = line.strip()
        
        if not stripped:
            formatted_lines.append('')
            continue
        
        if stripped.startswith(('}', ']', ')', '</')):
            indent_level = max(0, indent_level - 1)
        
        current_indent = '  ' * indent_level
        formatted_line = current_indent + stripped
        formatted_lines.append(formatted_line)
        
        if stripped.endswith(('{', '[', '(')):
            indent_level += 1
        
        if stripped.endswith('>') and not stripped.startswith('</') and '/>' not in stripped:
            if not any(x in stripped for x in ['=', 'const', 'let', 'var']):
                indent_level += 1
    
    return '\n'.join(formatted_lines)

def _is_prettier_available() -> bool:
    try:
        result = subprocess.run(
            ["prettier", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False

def _parse_prettier_error(stderr: str, language: str) -> str:
    error_text = stderr.strip()
    
    if not error_text:
        return "Unknown Prettier error"
    
    if "SyntaxError" in error_text:
        if "'>' expected" in error_text:
            return "TypeScript/JSX syntax error - likely React component issue"
        elif "JSX" in error_text:
            return "JSX syntax error in React component"
        else:
            return f"TypeScript syntax error - {error_text.split(':')[-1].strip()}"
    
    lines = [line.strip() for line in error_text.split('\n') if line.strip()]
    for line in lines:
        if line and not any(x in line for x in ["prettier", "version", "---"]):
            clean_error = re.sub(r'^\[error\]\s*', '', line)
            return clean_error
    
    return f"Prettier error for {language}"