"""Generate immutable Python domain classes from 01-domain.puml."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
CLASS = re.compile(r"^(abstract )?class (\w+)(?: <<(\w+)>>)? \{\n(.*?)^\}", re.M | re.S)
ATTRIBUTE = re.compile(r"^\s*\+(\w+): (.+)$", re.M)
INHERITANCE = re.compile(r"^(\w+) <\|-- (\w+)$", re.M)
RELATION = re.compile(r'^([\w]+) "([^"]+)" (\S+) "([^"]+)" (\w+) : (\w+)$', re.M)


def generate(model: str) -> str:
    parents = {child: parent for parent, child in INHERITANCE.findall(model)}
    relations = {
        (owner, name): (arrow, left, right, target)
        for owner, left, arrow, right, target, name in RELATION.findall(model)
    }
    header = (
        '"""Generated from models/01-domain.puml by tools/model_to_code.py."""\n\n'
        "from __future__ import annotations\n\n"
        "from abc import ABC, abstractmethod\n"
        "from dataclasses import dataclass, field\n"
        "from datetime import date"
    )
    blocks = [header]
    for abstract, name, kind, attributes in CLASS.findall(model):
        parent = parents.get(name, "ABC" if abstract else "")
        bases = f"({parent})" if parent else ""
        lines = ["@dataclass(frozen=True)", f"class {name}{bases}:"]
        for attribute, data_type in ATTRIBUTE.findall(attributes):
            line = f"    {attribute}: {data_type}"
            if (name, attribute) in relations:
                line += f' = field(metadata={{"uml": {relations[name, attribute]!r}}})'
            lines.append(line)
        if abstract:
            lines.extend(["", "    @property", "    @abstractmethod", "    def kind(self) -> str:",
                          "        raise NotImplementedError"])
        if kind:
            lines.extend(["", "    @property", "    def kind(self) -> str:", f"        return {kind!r}"])
        blocks.append("\n".join(lines))
    return "\n\n\n".join(blocks) + "\n"


if __name__ == "__main__":
    model = (ROOT / "models" / "01-domain.puml").read_text(encoding="utf-8")
    (ROOT / "university" / "domain.py").write_text(generate(model), encoding="utf-8", newline="\n")
