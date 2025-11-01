import subprocess
import tempfile
import os
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Supported languages with their file extensions
CLANG_SUPPORTED_LANGS = {
    "c": ".c",
    "cpp": ".cpp",
    "cc": ".cc",  # Additional C++ extension
    "cxx": ".cxx"  # Additional C++ extension
}

def format_clang(code: str, language: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Format C/C++ code using clang-format with robust error handling
    
    Args:
        code: The source code to format
        language: Programming language (c, cpp, etc.)
    
    Returns:
        Tuple (formatted_code, error_message)
        - formatted_code: Successfully formatted code, or original code on error
        - error_message: None if successful, error description if failed
    """
    
    # Validate input
    if not code or not code.strip():
        return None, "Code cannot be empty"
    
    if language not in CLANG_SUPPORTED_LANGS:
        return None, f"Unsupported language for clang-format: {language}"
    
    extension = CLANG_SUPPORTED_LANGS[language]
    temp_file = None
    
    try:
        # Create temporary file with proper encoding
        with tempfile.NamedTemporaryFile(
            delete=False, 
            suffix=extension, 
            mode="w", 
            encoding='utf-8'
        ) as tmp:
            temp_file = tmp.name
            tmp.write(code)
            tmp.flush()
        
        # Check if clang-format is available
        if not _is_clang_format_available():
            logger.warning("clang-format not found in system PATH")
            return code, "clang-format tool not available on server"
        
        # Execute clang-format with timeout
        result = subprocess.run(
            ["clang-format", "-style=file", temp_file],
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            encoding='utf-8'
        )
        
        # Check process results
        if result.returncode != 0:
            error_msg = result.stderr.strip() or f"clang-format exited with code {result.returncode}"
            logger.error(f"clang-format failed: {error_msg}")
            return code, f"Formatting failed: {error_msg}"
        
        if not result.stdout or not result.stdout.strip():
            logger.warning("clang-format returned empty output")
            return code, "Formatter returned empty output"
        
        formatted_code = result.stdout.strip()
        
        # Verify the output is different from input (basic sanity check)
        if formatted_code == code.strip():
            logger.info("No formatting changes applied - code may already be formatted")
            return formatted_code, None
        
        logger.info(f"Successfully formatted {language} code")
        return formatted_code, None
        
    except subprocess.TimeoutExpired:
        logger.error("clang-format timed out")
        return code, "Formatting timed out - code may be too large or complex"
    
    except UnicodeDecodeError as e:
        logger.error(f"Encoding error: {str(e)}")
        return code, "Invalid character encoding in source code"
    
    except Exception as e:
        logger.error(f"Unexpected error in clang_formatter: {str(e)}", exc_info=True)
        return code, f"Internal formatting error: {str(e)}"
    
    finally:
        # Clean up temporary file
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file {temp_file}: {str(e)}")


def _is_clang_format_available() -> bool:
    """
    Check if clang-format is available in the system PATH
    """
    try:
        result = subprocess.run(
            ["clang-format", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        return False


def get_clang_supported_languages() -> dict:
    """
    Return supported languages for frontend validation
    """
    return CLANG_SUPPORTED_LANGS.copy()