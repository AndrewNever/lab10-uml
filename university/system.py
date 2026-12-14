"""Operations offered by the university information system."""

from dataclasses import replace

from .domain import Course, Employee, Faculty, Participation, Project, ResearchAssociate, University


class UniversitySystem:
    university: University

    def __init__(self, university: University) -> None:
        self.university = university

    def list_faculties(self) -> tuple[Faculty, ...]:
        return self.university.faculties

    def list_employees(self) -> tuple[Employee, ...]:
        return self.university.employees

    def count_employees(self) -> int:
        return len(self.university.employees)

    def list_projects(self) -> tuple[Project, ...]:
        return self.university.projects

    def project_participants(self, project: Project) -> tuple[Participation, ...]:
        return tuple(p for p in self.university.participations if p.project == project)

    def list_courses(self) -> tuple[Course, ...]:
        return self.university.courses

    def add_participation(self, ssn: int, project_id: str, hours: int) -> University:
        employee = next((e for e in self.university.employees if e.ssn == ssn), None)
        if employee is None:
            raise ValueError(f"Сотрудник {ssn} не найден")
        if not isinstance(employee, ResearchAssociate):
            raise ValueError(f"Сотрудник {ssn} не является научным сотрудником")
        project = next((p for p in self.university.projects if p.id == project_id), None)
        if project is None:
            raise ValueError(f"Проект {project_id} не найден")
        if hours <= 0:
            raise ValueError("Часы участия должны быть положительными")
        if any(p.researcher == employee for p in self.project_participants(project)):
            raise ValueError(f"Сотрудник {ssn} уже участвует в проекте {project_id}")
        participation = Participation(employee, project, hours)
        return replace(self.university, participations=(*self.university.participations, participation))
