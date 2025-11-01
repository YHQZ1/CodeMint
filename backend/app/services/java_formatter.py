import subprocess
import tempfile
import os
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

def format_java(code: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Format Java code using google-java-format with robust error handling
    
    Args:
        code: The Java source code to format
    
    Returns:
        Tuple (formatted_code, error_message)
        - formatted_code: Successfully formatted code, or original code on error
        - error_message: None if successful, error description if failed
    """
    
    # Validate input
    if not code or not code.strip():
        return None, "Java code cannot be empty"
    
    # Basic Java syntax validation
    if not _looks_like_java_code(code):
        return code, "Code doesn't appear to be valid Java syntax"
    
    temp_file = None
    
    try:
        # Create temporary file with proper encoding
        with tempfile.NamedTemporaryFile(
            delete=False, 
            suffix=".java", 
            mode="w", 
            encoding='utf-8'
        ) as tmp:
            temp_file = tmp.name
            tmp.write(code)
            tmp.flush()
        
        # Check if google-java-format is available
        if not _is_java_formatter_available():
            logger.warning("google-java-format not found in system PATH")
            return code, "google-java-format tool not available on server"
        
        # Execute google-java-format with timeout and error handling
        result = subprocess.run(
            ["google-java-format", tmp.name],
            capture_output=True,
            text=True,
            timeout=30,  # 30 second timeout
            encoding='utf-8'
        )
        
        # Check process results
        if result.returncode != 0:
            error_msg = result.stderr.strip() or f"google-java-format exited with code {result.returncode}"
            
            # Provide more user-friendly error messages for common issues
            if "class, interface, or enum expected" in error_msg:
                error_msg = "Invalid Java code: missing class, interface, or enum declaration"
            elif "error:" in error_msg.lower():
                # Extract the main error message
                error_lines = [line for line in error_msg.split('\n') if 'error:' in line.lower()]
                if error_lines:
                    error_msg = f"Java syntax error: {error_lines[0].split('error:')[-1].strip()}"
            
            logger.error(f"google-java-format failed: {error_msg}")
            return code, f"Java formatting failed: {error_msg}"
        
        if not result.stdout or not result.stdout.strip():
            logger.warning("google-java-format returned empty output")
            return code, "Formatter returned empty output - code may be too malformed"
        
        formatted_code = result.stdout.strip()
        
        # Verify the output is valid Java
        if not _looks_like_java_code(formatted_code):
            logger.warning("Formatter output doesn't look like valid Java")
            return code, "Formatter produced invalid Java code"
        
        # Check if formatting actually changed anything
        if formatted_code == code.strip():
            logger.info("No formatting changes applied - Java code may already be properly formatted")
            return formatted_code, None
        
        logger.info("Successfully formatted Java code")
        return formatted_code, None
        
    except subprocess.TimeoutExpired:
        logger.error("google-java-format timed out")
        return code, "Formatting timed out - Java code may be too large or complex"
    
    except UnicodeDecodeError as e:
        logger.error(f"Encoding error: {str(e)}")
        return code, "Invalid character encoding in Java source code"
    
    except Exception as e:
        logger.error(f"Unexpected error in java_formatter: {str(e)}", exc_info=True)
        return code, f"Internal Java formatting error: {str(e)}"
    
    finally:
        # Clean up temporary file
        if temp_file and os.path.exists(temp_file):
            try:
                os.remove(temp_file)
            except Exception as e:
                logger.warning(f"Failed to clean up temp file {temp_file}: {str(e)}")


def _is_java_formatter_available() -> bool:
    """
    Check if google-java-format is available in the system PATH
    """
    try:
        result = subprocess.run(
            ["google-java-format", "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
        return False


def _looks_like_java_code(code: str) -> bool:
    """
    Basic heuristic to check if the code looks like Java
    """
    code_clean = code.strip()
    
    # Empty code is not valid Java
    if not code_clean:
        return False
    
    # Check for common Java patterns
    java_indicators = [
        'public class', 'class ', 'interface ', 'enum ',
        'import ', 'package ', 'public static void main',
        'private ', 'protected ', 'public ', '@Override'
    ]
    
    # Count how many Java indicators are present
    indicator_count = sum(1 for indicator in java_indicators if indicator in code_clean)
    
    # If we have at least one strong indicator, it's probably Java
    strong_indicators = ['public class', 'class ', 'interface ', 'enum ']
    has_strong_indicator = any(indicator in code_clean for indicator in strong_indicators)
    
    return has_strong_indicator or indicator_count >= 2


def validate_java_code(code: str) -> Tuple[bool, str]:
    """
    Validate Java code before formatting attempt
    """
    if not code or not code.strip():
        return False, "Code cannot be empty"
    
    if not _looks_like_java_code(code):
        return False, "Code doesn't appear to be valid Java syntax"
    
    return True, "Code appears to be valid Java"