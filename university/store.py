"""Read and validate university records and export them as UTF-8 JSON."""

from datetime import date
import json
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypeVar

from .domain import (AdministrativeEmployee, Course, Employee, Faculty, Institute, Lecturer,
                     Participation, Project, ResearchAssociate, University)


T = TypeVar("T")
K = TypeVar("K", int, str)


def collection(value: object, label: str) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{label}: ожидается список")
    return value


def label(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Ожидается непустая строка")
    return value.strip()


def positive_int(value: object) -> int:
    if type(value) is not int or value <= 0:
        raise ValueError("Ожидается положительное целое число")
    return value


def positive_duration(value: object) -> float:
    if type(value) not in (int, float) or not isfinite(value) or value <= 0:
        raise ValueError("Количество часов курса в неделю должно быть положительным")
    return float(value)


def index(items: list[T], key: str, entity: str) -> dict:
    indexed = {}
    for item in items:
        value = getattr(item, key)
        if value in indexed:
            raise ValueError(f"Код {entity} {value} повторяется")
        indexed[value] = item
    return indexed


def lookup(items: dict[K, T], key: K, role: str) -> T:
    if key not in items:
        raise ValueError(f"{role} {key} не найден")
    return items[key]


def distinct(items: list[K], owner: str) -> None:
    if len(set(items)) != len(items):
        raise ValueError(f"{owner}: повторяющиеся ссылки")


class JsonUniversityStore:
    def load(self, path: Path) -> University:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        try:
            return self._decode(data)
        except KeyError as error:
            raise ValueError(f"Пропущено обязательное поле {error.args[0]}") from error
        except (TypeError, AttributeError, OverflowError) as error:
            raise ValueError("Недопустимый формат поля JSON") from error

    def _decode(self, data: dict) -> University:
        faculty_rows = collection(data["faculties"], "Факультеты")
        groups = [self._institutes(row) for row in faculty_rows]
        institutes = index([institute for group in groups for institute in group], "id", "кафедры")
        if not groups:
            raise ValueError("В университете нужен хотя бы один факультет")

        employees = index([self._employee(row, institutes)
                           for row in collection(data["employees"], "Сотрудники")], "ssn", "сотрудника")
        faculties = [Faculty(label(row["id"]), label(row["name"]),
                             lookup(employees, positive_int(row["dean"]), "Декан"), group)
                     for row, group in zip(faculty_rows, groups)]
        index(faculties, "id", "факультета")
        distinct([f.dean.ssn for f in faculties], "Деканы факультетов")

        researchers = {key: value for key, value in employees.items() if isinstance(value, ResearchAssociate)}
        staffed = {institute.id for person in researchers.values() for institute in person.institutes}
        for key in institutes.keys() - staffed:
            raise ValueError(f"На кафедре {key} нужен хотя бы один научный сотрудник")

        projects = index([self._project(row) for row in collection(data["projects"], "Проекты")], "id", "проекта")
        participations = [Participation(lookup(researchers, positive_int(row["researcher"]), "Научный сотрудник"),
                                        lookup(projects, label(row["project"]), "Проект"), positive_int(row["hours"]))
                          for row in collection(data["participations"], "Участие в проектах")]
        pairs = [(p.researcher.ssn, p.project.id) for p in participations]
        if len(set(pairs)) != len(pairs):
            raise ValueError("Повторяющееся участие сотрудника в проекте")
        for key in projects.keys() - {p.project.id for p in participations}:
            raise ValueError(f"Проекту {key} нужен хотя бы один научный сотрудник")

        lecturers = {key: value for key, value in employees.items() if isinstance(value, Lecturer)}
        courses = [self._course(row, lecturers) for row in collection(data["courses"], "Курсы")]
        index(courses, "id", "курса")
        for key in lecturers.keys() - {lecturer.ssn for course in courses for lecturer in course.lecturers}:
            raise ValueError(f"У преподавателя {key} должен быть хотя бы один курс")

        return University(label(data["name"]), tuple(faculties), tuple(employees.values()),
                          tuple(projects.values()), tuple(participations), tuple(courses))

    def _institutes(self, row: dict) -> tuple[Institute, ...]:
        entries = collection(row["institutes"], "Кафедры")
        if not entries:
            raise ValueError(f"Факультету {row['id']} нужна хотя бы одна кафедра")
        return tuple(Institute(label(r["id"]), label(r["name"]), label(r["address"])) for r in entries)

    def _employee(self, row: dict, institutes: dict[str, Institute]) -> Employee:
        ssn, name, email = positive_int(row["ssn"]), label(row["name"]), label(row["email"])
        if email.count("@") != 1 or any(not part or part.split() != [part] for part in email.split("@")):
            raise ValueError(f"Недопустимый e-mail сотрудника {ssn}")
        kind = label(row["kind"])
        if kind == "administrative":
            return AdministrativeEmployee(ssn, name, email)
        employee_types = {"research": ResearchAssociate, "lecturer": Lecturer}
        if kind not in employee_types:
            raise ValueError(f"Неизвестный вид сотрудника: {kind}")
        codes = [label(code) for code in collection(row["institutes"], "Кафедры сотрудника")]
        if not codes:
            raise ValueError(f"Сотруднику {ssn} нужна хотя бы одна кафедра")
        distinct(codes, f"Кафедры сотрудника {ssn}")
        return employee_types[kind](ssn, name, email, label(row["field_of_study"]),
                                    tuple(lookup(institutes, code, "Код кафедры") for code in codes))

    def _project(self, row: dict) -> Project:
        project = Project(label(row["id"]), label(row["name"]), date.fromisoformat(row["start"]),
                          date.fromisoformat(row["end"]))
        if project.end < project.start:
            raise ValueError(f"Проект {project.id}: дата окончания раньше даты начала")
        return project

    def _course(self, row: dict, lecturers: dict[int, Lecturer]) -> Course:
        course_id = positive_int(row["id"])
        codes = [positive_int(code) for code in collection(row["lecturers"], "Преподаватели курса")]
        if not codes:
            raise ValueError(f"Курсу {course_id} нужен хотя бы один преподаватель")
        distinct(codes, f"Преподаватели курса {course_id}")
        return Course(course_id, label(row["name"]), positive_duration(row["weekly_duration"]),
                      tuple(lookup(lecturers, code, "Преподаватель") for code in codes))

    def save(self, university: University, path: Path) -> None:
        data = self._encode(university)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
            temp_path = Path(stream.name)
        try:
            temp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)

    def _encode(self, university: University) -> dict:
        employees = []
        for person in university.employees:
            entry = {"ssn": person.ssn, "name": person.name, "email": person.email, "kind": person.kind}
            if isinstance(person, ResearchAssociate):
                entry.update(field_of_study=person.field_of_study, institutes=[i.id for i in person.institutes])
            employees.append(entry)
        return {
            "name": university.name,
            "faculties": [{"id": f.id, "name": f.name, "dean": f.dean.ssn,
                           "institutes": [{"id": i.id, "name": i.name, "address": i.address} for i in f.institutes]}
                          for f in university.faculties],
            "employees": employees,
            "projects": [{"id": p.id, "name": p.name, "start": p.start.isoformat(), "end": p.end.isoformat()}
                         for p in university.projects],
            "participations": [{"researcher": p.researcher.ssn, "project": p.project.id, "hours": p.hours}
                               for p in university.participations],
            "courses": [{"id": c.id, "name": c.name, "weekly_duration": c.weekly_duration,
                         "lecturers": [person.ssn for person in c.lecturers]} for c in university.courses],
        }
