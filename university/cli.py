"""Console input and output for the university information system."""

import argparse
from pathlib import Path
import sys

from .domain import ResearchAssociate
from .store import JsonUniversityStore
from .system import UniversitySystem


class UniversityCLI:
    store: JsonUniversityStore

    def __init__(self) -> None:
        self.store = JsonUniversityStore()

    def show(self, source: Path, section: str) -> None:
        university = self.store.load(source)
        system = UniversitySystem(university)
        print(university.name)
        sections = {"structure": self._structure, "staff": self._staff,
                    "projects": self._projects, "courses": self._courses}
        for key, display in sections.items():
            if section in (key, "all"):
                print()
                display(system)

    def _structure(self, system: UniversitySystem) -> None:
        print("Факультеты и кафедры")
        for faculty in system.list_faculties():
            print(f"  {faculty.id}  {faculty.name} | Декан: {faculty.dean.name}")
            for institute in faculty.institutes:
                print(f"      {institute.id}  {institute.name} ({institute.address})")

    def _staff(self, system: UniversitySystem) -> None:
        print(f"Сотрудников: {system.count_employees()}")
        roles = {"administrative": "административный сотрудник", "research": "научный сотрудник",
                 "lecturer": "преподаватель"}
        for employee in system.list_employees():
            print(f"  {employee.ssn}  {employee.name} | {roles[employee.kind]} | {employee.email}")
            if isinstance(employee, ResearchAssociate):
                codes = ", ".join(i.id for i in employee.institutes)
                print(f"        {employee.field_of_study} | кафедры: {codes}")

    def _projects(self, system: UniversitySystem) -> None:
        print("Проекты и часы участия")
        for project in system.list_projects():
            print(f"  {project.id}  {project.name} ({project.start:%d.%m.%Y} – {project.end:%d.%m.%Y})")
            for participant in system.project_participants(project):
                print(f"        {participant.researcher.name} — {participant.hours} ч")

    def _courses(self, system: UniversitySystem) -> None:
        print("Учебные курсы")
        for course in system.list_courses():
            lecturers = ", ".join(person.name for person in course.lecturers)
            print(f"  {course.id}  {course.name} | {course.weekly_duration:g} ч/нед. | {lecturers}")

    def assign(self, source: Path, ssn: int, project_id: str, hours: int, output: Path) -> None:
        university = self.store.load(source)
        system = UniversitySystem(university)
        updated = system.add_participation(ssn, project_id, hours)
        self.store.save(updated, output)
        print(f"Участие добавлено: сотрудник {ssn}, проект {project_id}, {hours} ч")
        print(f"Данные сохранены: {output}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Университетская информационная система")
    commands = parser.add_subparsers(dest="command", required=True)
    show = commands.add_parser("show", help="просмотреть университетские данные")
    show.add_argument("source", type=Path, help="входной JSON")
    show.add_argument("--section", choices=("all", "structure", "staff", "projects", "courses"), default="all")
    assign = commands.add_parser("assign", help="добавить участие и сохранить результат")
    assign.add_argument("source", type=Path, help="входной JSON")
    assign.add_argument("ssn", type=int, help="код научного сотрудника")
    assign.add_argument("project", help="код проекта")
    assign.add_argument("hours", type=int, help="количество часов участия")
    assign.add_argument("--output", type=Path, required=True, help="выходной JSON")
    args = parser.parse_args()
    cli = UniversityCLI()
    try:
        if args.command == "show":
            cli.show(args.source, args.section)
        else:
            cli.assign(args.source, args.ssn, args.project, args.hours, args.output)
    except (OSError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    return 0
