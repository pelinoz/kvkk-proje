from pydantic import BaseModel
from typing import Dict, Optional


class MaskRequest(BaseModel):
    text: str


class MaskResponse(BaseModel):
    masked_text: str
    vault: Dict[str, str]


class UnmaskRequest(BaseModel):
    masked_text: str
    vault: Dict[str, str]


class UnmaskResponse(BaseModel):
    unmasked_text: str


class ProxyChatRequest(BaseModel):
    text: str
    mode: str = "simulated"  # "simulated" veya "live"
    api_key: Optional[str] = None


class ProxyChatResponse(BaseModel):
    masked_prompt: str
    vault: Dict[str, str]
    llm_raw_response: str
    final_unmasked_response: str
    used_mode: str
