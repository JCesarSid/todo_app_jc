from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.task import Difficulty, Priority, Status


class TaskCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=2000, examples=["Implement login endpoint"])
    module: str = Field(..., min_length=1, max_length=100, examples=["Authentication"])
    estimation_hours: float = Field(default=0.0, ge=0, examples=[4.0])
    actual_working_hours: float = Field(default=0.0, ge=0, examples=[0.0])
    points: int = Field(default=0, ge=0, examples=[5])
    priority: Priority = Field(default=Priority.MEDIUM, examples=[Priority.HIGH])
    difficulty: Difficulty = Field(default=Difficulty.MEDIUM, examples=[Difficulty.HARD])
    status: Status = Field(default=Status.TODO, examples=[Status.TODO])
    notes: str | None = Field(default=None, max_length=5000, examples=["Needs OAuth2 integration"])


class TaskUpdate(BaseModel):
    """Full update (PUT) — all fields optional, at least one required in practice."""
    description: str | None = Field(default=None, min_length=1, max_length=2000)
    module: str | None = Field(default=None, min_length=1, max_length=100)
    estimation_hours: float | None = Field(default=None, ge=0)
    actual_working_hours: float | None = Field(default=None, ge=0)
    points: int | None = Field(default=None, ge=0)
    priority: Priority | None = None
    difficulty: Difficulty | None = None
    status: Status | None = None
    notes: str | None = Field(default=None, max_length=5000)


class TaskPatch(BaseModel):
    """Partial update (PATCH) — intended for quick field updates like hours/notes."""
    actual_working_hours: float | None = Field(default=None, ge=0, examples=[3.5])
    notes: str | None = Field(default=None, max_length=5000, examples=["Updated after review"])
    status: Status | None = Field(default=None, examples=[Status.IN_PROGRESS])
    points: int | None = Field(default=None, ge=0)


class TaskPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    description: str
    module: str
    estimation_hours: float
    actual_working_hours: float
    points: int
    priority: Priority
    difficulty: Difficulty
    status: Status
    notes: str | None
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[TaskPublic]
