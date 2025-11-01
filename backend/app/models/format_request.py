from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

class Language(str, Enum):
    """Supported programming languages for formatting"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript" 
    HTML = "html"
    CSS = "css"
    JSON = "json"
    C = "c"
    CPP = "cpp"
    JAVA = "java"

class FormatRequest(BaseModel):
    """Request model for code formatting"""
    code: str = Field(..., min_length=1, description="Source code to format")
    language: Language = Field(..., description="Programming language of the code")
    
    class Config:
        schema_extra = {
            "example": {
                "code": "def hello_world():\nprint('Hello, World!')",
                "language": "python"
            }
        }

class FormatResponse(BaseModel):
    """Response model for formatted code"""
    formatted_code: Optional[str] = Field(None, description="Formatted code")
    error: Optional[str] = Field(None, description="Error message if formatting failed")
    warning: Optional[str] = Field(None, description="Warning message if applicable")
    
    class Config:
        schema_extra = {
            "example": {
                "formatted_code": "def hello_world():\n    print('Hello, World!')",
                "error": None,
                "warning": None
            }
        }

class HealthResponse(BaseModel):
    """Health check response model"""
    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="API version")

class SupportedLanguagesResponse(BaseModel):
    """Supported languages response model"""
    supported_languages: list[Language] = Field(..., description="List of supported languages")
    language_mapping: dict[Language, str] = Field(..., description="Language to formatter mapping")