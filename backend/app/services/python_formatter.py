import subprocess
import tempfile
import os
import logging
import ast
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

def format_python(code: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Format Python code using Black formatter with robust error handling
    
    Args:
        code: The Python source code to format
    
    Returns:
        Tuple (formatted_code, error_message)
        - formatted_code: Successfully formatted code, or original code on error
        - error_message: None if successful, error description if failed
    """
    
    # Validate input
    if not code or not code.strip():
        return None, "Python code cannot be empty"
    
    # Basic Python syntax validation using AST
    syntax_valid, syntax_error = _validate_python_syntax(code)
    if not syntax_valid:
        return code, f"Python syntax error: {syntax_error}"
    
    temp_file = None
    
    try:
        # Create temporary file with proper encoding
        with tempfile.NamedTemporaryFile(
            delete=False, 
            suffix=".py", 
            mode="w", 
            encoding='utf-8'
        ) as tmp:
            temp_file = tmp.name
            tmp.write(code)
            tmp.flush()
        
        # Check if Black formatter is available (changed from YAPF to match your spec)
        if not _is_black_available():
            logger.warning("Black formatter not found in system PATH")
            return code, "Black formatter not available on server"
        
        # Execute Black with timeout and specific settings
        result = subprocess.run(
            [
                "black",
                "--quiet",  # Suppress output except errors
                "--fast",   # Skip temporary sanity checks
                "-",        # Read from stdin
            ],
            input=code,
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            encoding='utf-8'
        )
        
        # Check process results
        if result.returncode != 0:
            error_msg = _parse_black_error(result.stderr, code)
            logger.error(f"Black formatter failed: {error_msg}")
            return code, f"Python formatting failed: {error_msg}"
        
        if not result.stdout or not result.stdout.strip():
            # Black might not output anything if no changes, but we should have the original
            logger.info("Black made no formatting changes")
            return code, None
        
        formatted_code = result.stdout.strip()
        
        # Validate that the formatted code is still valid Python
        formatted_valid, formatted_error = _validate_python_syntax(formatted_code)
        if not formatted_valid:
            logger.error(f"Black produced invalid Python: {formatted_error}")
            return code, f"Formatter produced invalid Python: {formatted_error}"
        
        # Check if formatting actually changed anything
        if formatted_code == code.strip():
            logger.info("No formatting changes applied - Python code may already be properly formatted")
            return formatted_code, None
        
        logger.info("Successfully formatted Python code")
        return formatted_code, None
        
    except subprocess.TimeoutExpired:
        logger.error("Black formatter timed out")
        return code, "Formatting timed out - Python code may be too large or complex"
    
    except UnicodeDecodeError as e:
        logger.error(f"Encoding error: {str(e)}")
        return code, "Invalid character encoding in Python source code"
    
    except Exception as e:
        logger.error(f"Unexpected error in python_formatter: {str(e)}", exc_info=True)
        return code, f"Internal Python formatting error: {str(e)}"
    
    finally:
        # Clean up temporary file
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file {temp_file}: {str(e)}")


def _is_black_available() -> bool:
    """
    Check if Black formatter is available in the system PATH
    """
    try:
        result = subprocess.run(
            ["black", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        return False


def _validate_python_syntax(code: str) -> Tuple[bool, str]:
    """
    Validate Python code syntax using AST parser
    """
    try:
        ast.parse(code)
        return True, ""
    except SyntaxError as e:
        # Provide user-friendly syntax error messages
        line_info = f" at line {e.lineno}, column {e.offset}" if e.lineno else ""
        error_msg = f"{e.msg}{line_info}"
        return False, error_msg
    except Exception as e:
        return False, f"Invalid Python code: {str(e)}"


def _parse_black_error(stderr: str, original_code: str) -> str:
    """
    Parse Black formatter error output and return user-friendly messages
    """
    error_text = stderr.strip()
    
    if not error_text:
        return "Unknown Black formatter error"
    
    # Common Black error patterns
    if "cannot format" in error_text.lower():
        if "parse failed" in error_text.lower():
            return "Python syntax error - cannot parse code"
        elif "invalid target" in error_text.lower():
            return "Invalid Python code structure"
        return "Black cannot format this code - check Python syntax"
    
    if "timeout" in error_text.lower():
        return "Formatting timeout - code may be too complex"
    
    if "permission" in error_text.lower():
        return "Formatter permission error"
    
    # Extract the main error message
    lines = [line.strip() for line in error_text.split('\n') if line.strip()]
    if lines:
        # Skip Black's version headers and get to the actual error
        for line in lines:
            if line and not line.startswith("black version") and not line.startswith("---"):
                return line
    
    return "Python formatting error"


def validate_python_code(code: str) -> Tuple[bool, str]:
    """
    Validate Python code before formatting attempt
    """
    if not code or not code.strip():
        return False, "Code cannot be empty"
    
    # Check for basic Python indicators
    if not _looks_like_python_code(code):
        return False, "Code doesn't appear to be valid Python syntax"
    
    # Validate syntax
    syntax_valid, syntax_error = _validate_python_syntax(code)
    if not syntax_valid:
        return False, f"Python syntax error: {syntax_error}"
    
    return True, "Code appears to be valid Python"


def _looks_like_python_code(code: str) -> bool:
    """
    Basic heuristic to check if the code looks like Python
    """
    code_clean = code.strip()
    
    # Empty code is not valid Python
    if not code_clean:
        return False
    
    # Check for Python-specific patterns
    python_indicators = [
        'def ', 'class ', 'import ', 'from ', 'import',
        'print(', 'if __name__', ' = ', '():', 'lambda ',
        '#', '"""', "'''", 'for ', 'while ', 'with '
    ]
    
    # Count how many Python indicators are present
    indicator_count = sum(1 for indicator in python_indicators if indicator in code_clean)
    
    # Python often uses indentation and colons
    has_indentation = any(line.startswith(' ') or line.startswith('\t') for line in code_clean.split('\n') if line.strip())
    has_colons = ':' in code_clean
    
    return indicator_count >= 2 or (has_indentation and has_colons)