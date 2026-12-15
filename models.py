from pydantic import BaseModel, ConfigDict, Field, model_validator


class Task(BaseModel):
    id: int
    title: str
    done: bool


class TaskStats(BaseModel):
    total: int
    completed: int
    pending: int


class Error(BaseModel):
    error: str


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(strict=True, min_length=1, examples=["Buy milk"])


class TaskUpdate(TaskCreate):
    title: str | None = Field(default=None, strict=True, min_length=1)
    done: bool | None = Field(default=None, strict=True)

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Send title and/or done")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
