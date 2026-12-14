"""Generated from models/01-domain.puml by tools/model_to_code.py."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Employee(ABC):
    ssn: int
    name: str
    email: str

    @property
    @abstractmethod
    def kind(self) -> str:
        raise NotImplementedError


@dataclass(frozen=True)
class AdministrativeEmployee(Employee):

    @property
    def kind(self) -> str:
        return 'administrative'


@dataclass(frozen=True)
class ResearchAssociate(Employee):
    field_of_study: str
    institutes: tuple[Institute, ...] = field(metadata={"uml": ('--o', '1..*', '1..*', 'Institute')})

    @property
    def kind(self) -> str:
        return 'research'


@dataclass(frozen=True)
class Lecturer(ResearchAssociate):

    @property
    def kind(self) -> str:
        return 'lecturer'


@dataclass(frozen=True)
class Institute:
    id: str
    name: str
    address: str


@dataclass(frozen=True)
class Faculty:
    id: str
    name: str
    dean: Employee = field(metadata={"uml": ('-->', '0..1', '1', 'Employee')})
    institutes: tuple[Institute, ...] = field(metadata={"uml": ('*--', '1', '1..*', 'Institute')})


@dataclass(frozen=True)
class Project:
    id: str
    name: str
    start: date
    end: date


@dataclass(frozen=True)
class Participation:
    researcher: ResearchAssociate = field(metadata={"uml": ('-->', '0..*', '1', 'ResearchAssociate')})
    project: Project = field(metadata={"uml": ('-->', '1..*', '1', 'Project')})
    hours: int


@dataclass(frozen=True)
class Course:
    id: int
    name: str
    weekly_duration: float
    lecturers: tuple[Lecturer, ...] = field(metadata={"uml": ('-->', '1..*', '1..*', 'Lecturer')})


@dataclass(frozen=True)
class University:
    name: str
    faculties: tuple[Faculty, ...] = field(metadata={"uml": ('*--', '1', '1..*', 'Faculty')})
    employees: tuple[Employee, ...] = field(metadata={"uml": ('o--', '1', '1..*', 'Employee')})
    projects: tuple[Project, ...] = field(metadata={"uml": ('*--', '1', '0..*', 'Project')})
    participations: tuple[Participation, ...] = field(metadata={"uml": ('*--', '1', '0..*', 'Participation')})
    courses: tuple[Course, ...] = field(metadata={"uml": ('*--', '1', '0..*', 'Course')})
