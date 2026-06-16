from pydantic import BaseModel
from typing import List, Optional

class TaskRequest(BaseModel):
    prompt: str

class TaskResponse(BaseModel):
    status: str
    prompt: str
    result: str
    mock_mode: bool

class ChatMessage(BaseModel):
    sender: str
    content: str

class ChatSessionResponse(BaseModel):
    session_id: str
    messages: List[ChatMessage]
