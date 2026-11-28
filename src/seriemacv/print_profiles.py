"""Project-owned editorial selections for HTML and PDF resumes."""

from hashlib import sha256
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from ruamel.yaml import YAML

PROFILE_ID = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class ProfileModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class EditorialEntry(ProfileModel):
    label: str = Field(min_length=1)
    text: str = Field(min_length=1)


class TechnicalGroup(ProfileModel):
    title: str = Field(min_length=1)
    entries: list[EditorialEntry] = Field(min_length=1)


class ExperienceSelection(ProfileModel):
    id: str = Field(pattern=PROFILE_ID)
    bullets: list[str] | None = None
    highlights: list[str] | None = None
    page_break_before: bool = False
    continue_after: int | None = Field(default=None, gt=0)


class PrintProfile(ProfileModel):
    schema_version: Literal[1]
    competencies_title: str = Field(min_length=1)
    competencies: list[EditorialEntry] = Field(min_length=1)
    technical_title: str = Field(min_length=1)
    technical_groups: list[TechnicalGroup] = Field(min_length=1)
    continuation: str = Field(min_length=1)
    experience: list[ExperienceSelection] = Field(min_length=1)


def item_key(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def select_items(
    items: list[str], keys: list[str] | None, record_id: str, field: str
) -> list[str]:
    if keys is None:
        return items
    indexed = {item_key(item): item for item in items}
    if len(keys) != len(set(keys)):
        raise ValueError(f"print profile selects duplicate {field} for {record_id}")
    if any(key not in indexed for key in keys):
        raise ValueError(
            f"print profile selection no longer matches {record_id}.{field}"
        )
    return [indexed[key] for key in keys]


def load_print_profile(
    project_path: Path, profile_id: str | None, locale: str
) -> PrintProfile | None:
    if profile_id is None:
        return None
    import re

    if not re.fullmatch(PROFILE_ID, profile_id) or not re.fullmatch(
        r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{2,8})*", locale
    ):
        raise ValueError("invalid print profile or locale identifier")
    root = project_path.resolve()
    path = root / "resume" / "profiles" / profile_id / f"{locale}.yml"
    if not path.resolve().is_relative_to(root) or path.resolve() != path:
        raise ValueError("print profile path must stay inside the project")
    return PrintProfile.model_validate(
        YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    )
