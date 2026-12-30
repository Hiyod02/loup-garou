from dataclasses import dataclass, asdict
import uuid

@dataclass
class Player:
    pseudo: str
    role: str = "Villageois"
    alive: bool = True
    lover: str | None = None
    is_captain: bool = False
    id: str = ""
    avatar: str = "initial"
    color: str = "#355D82"
    initial_role: str = ""
    model: str | None = None
    bredin: bool = False

    def __post_init__(self):
        if not self.id: self.id = str(uuid.uuid4())
        if not self.initial_role: self.initial_role = self.role

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        return cls(**data)
