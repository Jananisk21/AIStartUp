import re

from pydantic import BaseModel, Field, field_validator


class Register(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=190)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
            raise ValueError("Enter a valid email address")
        return v


class Login(BaseModel):
    email: str
    password: str


class Inputs(BaseModel):
    """Optional figures. Anything left empty is reported as unknown, never guessed."""
    currency: str = Field("INR", pattern="^(INR|USD|EUR|GBP)$")
    country: str | None = Field(None, max_length=80)
    stage: str | None = Field(None, pattern="^(idea|prototype|mvp|revenue)$")
    technical_team: bool | None = None
    budget: float | None = Field(None, gt=0, le=1e13)
    monthly_cost: float | None = Field(None, gt=0, le=1e12)
    price_monthly: float | None = Field(None, gt=0, le=1e10)
    customers_year1: float | None = Field(None, gt=0, le=1e10)
    target_count: float | None = Field(None, gt=0, le=1e10)
    target_pct: float | None = Field(None, gt=0, le=100)
    reach_pct: float | None = Field(None, gt=0, le=100)
    share_pct: float | None = Field(None, gt=0, le=100)


class NewAnalysis(BaseModel):
    title: str = Field("", max_length=120)
    description: str = Field(min_length=50, max_length=2000)
    industry: str | None = None
    inputs: Inputs = Inputs()
    llm: str | None = None


class UpdateAnalysis(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=120)
    description: str | None = Field(None, min_length=50, max_length=2000)
    industry: str | None = None
    inputs: Inputs | None = None
    llm: str | None = None


class Extract(BaseModel):
    description: str = Field(min_length=20, max_length=2000)


class Chat(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: int | None = None
    analysis_id: int | None = None
    llm: str | None = None


class Discover(BaseModel):
    industry: str
    audience: str | None = Field(None, pattern="^(Any|B2B|B2C)$")
    interest: str = Field("", max_length=200)
    country: str | None = Field(None, max_length=80)
    llm: str | None = None


class Weights(BaseModel):
    weights: dict[str, float]
