from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    city: str = "Unknown"
    air_quality: dict = Field(default_factory=dict)
    profile: dict = Field(default_factory=dict)

class RoutineRequest(BaseModel):
    city: str = "Coimbatore"
    air_quality: dict = Field(default_factory=dict)
    profile: dict = Field(default_factory=dict)
