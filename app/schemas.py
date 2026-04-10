from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    text: str = Field(..., min_length=1)
    voice: str | None = None
    speed: float = Field(1.0, ge=0.5, le=2.0)


class JobOut(BaseModel):
    id: str
    status: str
    voice: str
    speed: float
    audio_path: str | None = None
    error: str | None = None

    class Config:
        from_attributes = True
