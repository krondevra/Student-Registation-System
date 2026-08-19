import ast
import json
from pathlib import Path
from statistics import mean
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent.parent
APP_DIR = PROJECT_DIR / "app"
OUTPUT_JSON = PROJECT_DIR / "tests" / "metrics.json"
OUTPUT_TXT = PROJECT_DIR / "tests" / "metrics.txt"


class ClassMetricsVisitor(ast.NodeVisitor):
    def __init__(self, tree: ast.AST):
        self.tree = tree
        self.classes: dict[str, ast.ClassDef] = {}
        self.parents: dict[str, list[str]] = {}
        self.children: dict[str, list[str]] = {}
        self.class_files: dict[str, str] = {}
        self.visit(tree)

    def visit_ClassDef(self, node: ast.ClassDef) -> Any:
        self.classes[node.name] = node
        self.parents[node.name] = [self._base_name(base) for base in node.bases if self._base_name(base)]
        for base in self.parents[node.name]:
            self.children.setdefault(base, []).append(node.name)
        self.generic_visit(node)

    @staticmethod
    def _base_name(node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        if isinstance(node, ast.Subscript):
            return ClassMetricsVisitor._base_name(node.value)
        return ""


def count_loc(path: Path) -> int:
    total = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            total += 1
    return total


def method_attribute_sets(method: ast.FunctionDef) -> set[str]:
    attrs: set[str] = set()
    for node in ast.walk(method):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
            attrs.add(node.attr)
    return attrs


def called_method_names(node: ast.ClassDef) -> set[str]:
    calls: set[str] = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Call):
            func = item.func
            if isinstance(func, ast.Attribute):
                calls.add(func.attr)
            elif isinstance(func, ast.Name):
                calls.add(func.id)
    return calls


def referenced_class_names(node: ast.ClassDef, class_names: set[str]) -> set[str]:
    refs: set[str] = set()
    for item in ast.walk(node):
        if isinstance(item, ast.Name) and item.id in class_names and item.id != node.name:
            refs.add(item.id)
        if isinstance(item, ast.Constant) and isinstance(item.value, str) and item.value in class_names and item.value != node.name:
            refs.add(item.value)
    return refs


def inheritance_depth(name: str, parents: dict[str, list[str]]) -> int:
    direct_parents = parents.get(name, [])
    known_parents = [parent for parent in direct_parents if parent in parents]
    if not known_parents:
        return 0
    return 1 + max(inheritance_depth(parent, parents) for parent in known_parents)


def lcom_value(methods: list[ast.FunctionDef]) -> int:
    sets = [method_attribute_sets(method) for method in methods]
    if len(sets) < 2:
        return 0
    non_shared = 0
    shared = 0
    for left_index in range(len(sets)):
        for right_index in range(left_index + 1, len(sets)):
            if sets[left_index] & sets[right_index]:
                shared += 1
            else:
                non_shared += 1
    return max(non_shared - shared, 0)


def collect_metrics() -> dict[str, Any]:
    merged = ast.Module(body=[], type_ignores=[])
    file_locs: dict[str, int] = {}
    for path in sorted(APP_DIR.glob("*.py")):
        if path.name == "__init__.py":
            continue
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(path))
        file_locs[path.name] = count_loc(path)
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                setattr(node, "source_file", path.name)
            merged.body.append(node)

    visitor = ClassMetricsVisitor(merged)
    class_names = set(visitor.classes.keys())
    class_metrics: dict[str, dict[str, Any]] = {}
    for name, node in visitor.classes.items():
        methods = [item for item in node.body if isinstance(item, ast.FunctionDef)]
        wmc = len(methods)
        noc = len(visitor.children.get(name, []))
        dit = inheritance_depth(name, visitor.parents)
        cbo = len(referenced_class_names(node, class_names))
        rfc = wmc + len(called_method_names(node))
        lcom = lcom_value(methods)
        class_metrics[name] = {
            "file": getattr(node, "source_file", "unknown"),
            "WMC": wmc,
            "NOC": noc,
            "DIT": dit,
            "CBO": cbo,
            "RFC": rfc,
            "LCOM": lcom,
        }

    system = {
        "NC": len(class_metrics),
        "NOM": sum(item["WMC"] for item in class_metrics.values()),
        "DIT": max((item["DIT"] for item in class_metrics.values()), default=0),
        "LOC": sum(file_locs.values()),
    }
    averages = {
        metric: round(mean([item[metric] for item in class_metrics.values()]), 2) if class_metrics else 0
        for metric in ["WMC", "NOC", "DIT", "CBO", "RFC", "LCOM"]
    }
    return {"system": system, "averages": averages, "classes": class_metrics, "file_loc": file_locs}


def main() -> int:
    metrics = collect_metrics()
    OUTPUT_JSON.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    lines = ["Student Registration System metrics", ""]
    lines.append("System metrics:")
    for key, value in metrics["system"].items():
        lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("Average class metrics:")
    for key, value in metrics["averages"].items():
        lines.append(f"  {key}: {value}")
    lines.append("")
    lines.append("Class metrics:")
    for name, values in sorted(metrics["classes"].items()):
        metric_text = ", ".join(f"{key}={value}" for key, value in values.items() if key != "file")
        lines.append(f"  {name} ({values['file']}): {metric_text}")
    OUTPUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
