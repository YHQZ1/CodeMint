from pydantic import BaseModel

class FormatRequest(BaseModel):
    code: str
    language: str
