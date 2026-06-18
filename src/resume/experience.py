"""个人经历库管理。"""
import json
import shutil
from pathlib import Path
from typing import Any

from config.settings import EXPERIENCE_EXAMPLE_PATH, EXPERIENCE_PATH


class ExperienceStore:
    def __init__(self, path: Path = EXPERIENCE_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            if EXPERIENCE_EXAMPLE_PATH.exists():
                shutil.copy(EXPERIENCE_EXAMPLE_PATH, self.path)
            else:
                self.save(self.default_experience())

    @staticmethod
    def default_experience() -> dict[str, Any]:
        return {
            "skills": [],
            "projects": [],
            "work_experience": [],
        }

    def load(self) -> dict[str, Any]:
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def save(self, data: dict[str, Any]) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
