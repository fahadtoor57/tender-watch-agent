"""Load and validate the company profile."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CompanyProfile(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    sectors: list[str] = Field(min_length=1)
    categories: list[str] = []
    locations: list[str] = []
    budget_min: float = Field(default=0, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    past_experience: list[str] = []
    registrations: list[str] = []

    @model_validator(mode="after")
    def check_budget(self) -> "CompanyProfile":
        if self.budget_max is not None and self.budget_max < self.budget_min:
            raise ValueError("budget_max must be greater than or equal to budget_min")
        return self


def load_profile(path: str | Path = "config/company_profile.json") -> CompanyProfile:
    return CompanyProfile.model_validate_json(Path(path).read_text(encoding="utf-8-sig"))
