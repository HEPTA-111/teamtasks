# teamtasks/lib/tasklib/models.py
from dataclasses import dataclass

@dataclass
class ListData:
    id: int
    title: str
    description: str
    owner: str

@dataclass
class TaskData:
    id: int
    title: str
    description: str
    done: bool
    list_id: int
