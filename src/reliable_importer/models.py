from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Policy:
    minimum_stock: int
    skip_invalid: bool
    categories: tuple[str, ...]


@dataclass(frozen=True)
class Config:
    source: Path
    target: Path
    log: Path
    level: str
    policy: Policy


@dataclass
class Stats:
    total: int = 0
    valid: int = 0
    invalid: int = 0
    low: int = 0
    exported: int = 0

    def __str__(self) -> str:
        return (
            f"Усього {self.total}, коректних {self.valid}, "
            f"помилок {self.invalid}, малий запас {self.low}, "
            f"експортовано {self.exported}"
        )
