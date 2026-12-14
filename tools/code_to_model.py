"""Reconstruct PlantUML classes, signatures, and typed relationships from Python ASTs."""

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def signature(method: ast.FunctionDef) -> str:
    args = [f"{a.arg}: {ast.unparse(a.annotation)}" for a in method.args.args if a.arg != "self"]
    return f"{method.name}({', '.join(args)}): {ast.unparse(method.returns)}"


def reverse(source: Path) -> str:
    classes = {}
    for path in sorted(source.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        classes.update((node.name, node) for node in tree.body if isinstance(node, ast.ClassDef))

    diagram = ["@startuml", "!include theme.iuml", "!pragma layout smetana",
               "title Университетская ИС — диаграмма классов по Python-коду",
               "hide circle", "skinparam classAttributeIconSize 0", ""]
    relations = []
    for name, cls in classes.items():
        bases = [ast.unparse(base) for base in cls.bases]
        abstract = "abstract " if "ABC" in bases else ""
        diagram.append(f"{abstract}class {name} {{")
        relations.extend(f"{base} <|-- {name}" for base in bases if base in classes)
        for node in cls.body:
            if isinstance(node, ast.AnnAssign):
                attribute, annotation = ast.unparse(node.target), ast.unparse(node.annotation)
                diagram.append(f"  +{attribute}: {annotation}")
                if isinstance(node.value, ast.Call) and ast.unparse(node.value.func) == "field":
                    metadata = next((kw.value for kw in node.value.keywords if kw.arg == "metadata"), None)
                    if metadata is not None and "uml" in ast.literal_eval(metadata):
                        arrow, left, right, target = ast.literal_eval(metadata)["uml"]
                        relations.append(f'{name} "{left}" {arrow} "{right}" {target} : {attribute}')
                elif annotation in classes:
                    relations.append(f'{name} "0..*" --> "1" {annotation} : {attribute}')
            if isinstance(node, ast.FunctionDef):
                decorators = {ast.unparse(decorator) for decorator in node.decorator_list}
                if "property" in decorators:
                    diagram.append(f"  +{node.name}: {ast.unparse(node.returns)} {{readOnly}}")
                else:
                    visibility = "-" if node.name.startswith("_") and node.name != "__init__" else "+"
                    diagram.append(f"  {visibility}{signature(node)}")
        diagram.append("}")
    return "\n".join([*diagram, "", *relations, "@enduml", ""])


if __name__ == "__main__":
    result = reverse(ROOT / "university")
    (ROOT / "models" / "05-reversed.puml").write_text(result, encoding="utf-8", newline="\n")
