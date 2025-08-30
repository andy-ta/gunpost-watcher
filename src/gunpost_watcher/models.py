from dataclasses import dataclass, field
from typing import Optional, Set

@dataclass
class Ad:
    id: str
    url: str
    title: str = ""
    price: str = ""
    location: str = ""
    posted: str = ""
    image: str = ""
    summary: str = ""

    @property
    def key(self) -> str:
        return self.id or self.url

@dataclass
class WatchEntry:
    url: str
    label: str = ""
    seen: Set[str] = field(default_factory=set)
    last_check: int = 0
