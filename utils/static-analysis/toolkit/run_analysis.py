#!/usr/bin/env python3
"""
=============================================================================
Python Static Analysis Toolkit
=============================================================================
Reusable static analysis tool for any Python codebase.
Covers: Cyclomatic Complexity, Code Duplication, and Code Smells.

Usage:
    python3 run_analysis.py <codebase_path> [OPTIONS]

Options:
    --exclude PATTERN     Exclude paths matching this pattern (repeatable)
    --skip-tests          Auto-skip test files and test directories
    --output FILE         Output HTML report filename (default: static_analysis_report.html)
    --top-n N             Number of top complex functions to highlight (default: 10)
    --min-dup-lines N     Minimum block size for duplication detection (default: 5)
    --title TEXT          Custom title for the report

Examples:
    python3 run_analysis.py /path/to/project
    python3 run_analysis.py /path/to/project --skip-tests
    python3 run_analysis.py /path/to/project --exclude v2 --exclude migrations --skip-tests
    python3 run_analysis.py /path/to/project --output my_report.html --title "My Project Analysis"
=============================================================================
"""

import ast
import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


# ─────────────────────────────────────────────────────────────────────────────
# Data models
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class ComplexityResult:
    file: str
    function: str
    line: int
    cc: int
    decision_points: dict
    func_lines: int = 0
    class_name: str = ""


@dataclass
class CodeSmell:
    smell_type: str
    file: str
    entity: str          # class or function name
    line: int
    description: str
    fix: str = ""


@dataclass
class DuplicationCluster:
    pattern_preview: str
    locations: list       # list of (file, start_line, end_line)
    block_size: int


# ─────────────────────────────────────────────────────────────────────────────
# Cyclomatic Complexity Analyzer
# ─────────────────────────────────────────────────────────────────────────────

class ComplexityAnalyzer(ast.NodeVisitor):
    """
    AST-based cyclomatic complexity calculator.

    CC = number of decision points + 1

    Decision points counted:
      if / elif         → +1 each branch
      for               → +1
      while             → +1
      except            → +1
      assert            → +1
      ternary (x if c)  → +1
      and / or          → +1 per extra operand
      comprehension ifs → +1 per condition
    """

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.results: list[ComplexityResult] = []
        self._func_stack: list[tuple[str, int, dict, str]] = []  # (name, line, dp, class)
        self._current_class: str = ""

    # ── class tracking ────────────────────────────────────────────────────

    def visit_ClassDef(self, node):
        prev = self._current_class
        self._current_class = node.name
        self.generic_visit(node)
        self._current_class = prev

    # ── function entry / exit ─────────────────────────────────────────────

    def visit_FunctionDef(self, node):
        dp: dict = defaultdict(int)
        self._func_stack.append((node.name, node.lineno, dp, self._current_class))
        self.generic_visit(node)
        self._func_stack.pop()

        total = sum(dp.values())
        func_lines = (node.end_lineno - node.lineno + 1) if hasattr(node, "end_lineno") else 0
        self.results.append(ComplexityResult(
            file=self.file_path,
            function=node.name,
            line=node.lineno,
            cc=total + 1,
            decision_points=dict(dp),
            func_lines=func_lines,
            class_name=self._current_class,
        ))

    visit_AsyncFunctionDef = visit_FunctionDef

    # ── decision-point visitors ───────────────────────────────────────────

    def _add(self, key: str, n: int = 1):
        if self._func_stack:
            self._func_stack[-1][2][key] += n

    def visit_If(self, node):
        self._add("if")
        self.generic_visit(node)

    def visit_For(self, node):
        self._add("for")
        self.generic_visit(node)

    def visit_While(self, node):
        self._add("while")
        self.generic_visit(node)

    def visit_ExceptHandler(self, node):
        self._add("except")
        self.generic_visit(node)

    def visit_Assert(self, node):
        self._add("assert")
        self.generic_visit(node)

    def visit_IfExp(self, node):          # ternary: x if cond else y
        self._add("ternary")
        self.generic_visit(node)

    def visit_BoolOp(self, node):         # and / or
        key = "and" if isinstance(node.op, ast.And) else "or"
        self._add(key, len(node.values) - 1)
        self.generic_visit(node)

    def visit_comprehension(self, node):  # [x for x in ... if ...]
        self._add("comprehension_if", len(node.ifs))
        self.generic_visit(node)

    def visit_Match(self, node):          # Python 3.10+ match/case
        self._add("case", len(node.cases))
        self.generic_visit(node)


# ─────────────────────────────────────────────────────────────────────────────
# Code Smell Detector
# ─────────────────────────────────────────────────────────────────────────────

# Fix suggestions keyed by smell type
_FIXES = {
    "Brain Method":
        "Break the function into smaller, single-purpose helpers. "
        "Each helper should do one thing and be independently testable.",
    "God Class":
        "Apply the Single Responsibility Principle. Extract cohesive groups of methods "
        "into focused service classes; keep this class as a thin Facade if needed.",
    "Long Parameter List":
        "Group related parameters into a Pydantic model or dataclass "
        "(e.g. class RequestParams(BaseModel): ...) and pass the object instead.",
    "Primitive Obsession":
        "Replace raw dict/string/int with a typed dataclass or Pydantic model. "
        "Use enums for discrete values.",
    "Tight Coupling":
        "Inject dependencies via the constructor instead of instantiating them inline. "
        "Use a factory function or DI container for complex cases.",
    "Dead Import":
        "Remove the unused import. Use 'ruff check --select F401' to automate this.",
    "Feature Envy":
        "Move the method to the class whose data it uses most, "
        "or introduce a dedicated service class.",
}


class SmellDetector(ast.NodeVisitor):
    """Detect common anti-patterns via AST inspection."""

    def __init__(self, file_path: str, source: str):
        self.file_path = file_path
        self.source_lines = source.splitlines()
        self.smells: list[CodeSmell] = []
        self._current_class: str = ""
        self._imported_names: set[str] = set()
        self._used_names: set[str] = set()

    # ── helpers ───────────────────────────────────────────────────────────

    def _smell(self, smell_type: str, entity: str, line: int, description: str):
        self.smells.append(CodeSmell(
            smell_type=smell_type,
            file=self.file_path,
            entity=entity,
            line=line,
            description=description,
            fix=_FIXES.get(smell_type, ""),
        ))

    # ── class ─────────────────────────────────────────────────────────────

    def visit_ClassDef(self, node):
        prev = self._current_class
        self._current_class = node.name

        methods = [
            n for n in node.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        if len(methods) > 10:
            self._smell(
                "God Class", node.name, node.lineno,
                f"{len(methods)} methods — spans multiple concerns"
            )

        self.generic_visit(node)
        self._current_class = prev

    # ── function ──────────────────────────────────────────────────────────

    def visit_FunctionDef(self, node):
        name = f"{self._current_class}.{node.name}" if self._current_class else node.name
        func_lines = (node.end_lineno - node.lineno + 1) if hasattr(node, "end_lineno") else 0

        # Brain Method — too long
        if func_lines > 30:
            self._smell(
                "Brain Method", name, node.lineno,
                f"{func_lines} lines — doing too many things"
            )

        # Long Parameter List
        all_args = node.args.args + node.args.kwonlyargs
        # Subtract 'self' / 'cls'
        param_count = len([a for a in all_args if a.arg not in ("self", "cls")])
        if param_count >= 5:
            self._smell(
                "Long Parameter List", name, node.lineno,
                f"{param_count} parameters — use a parameter object"
            )

        # Tight Coupling — direct instantiation of known heavy deps
        _tight_coupling_classes = {
            "MCPConnector", "AgenticOrchestrator", "ExecutionOrchestrator",
            "StepExecutor", "SQLAlchemyWorkflowRepository",
        }
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                func_called = ""
                if isinstance(child.func, ast.Name):
                    func_called = child.func.id
                elif isinstance(child.func, ast.Attribute):
                    func_called = child.func.attr
                if func_called in _tight_coupling_classes:
                    self._smell(
                        "Tight Coupling", name, node.lineno,
                        f"Directly instantiates {func_called!r} — inject as dependency instead"
                    )
                    break   # one per function is enough

        # Primitive Obsession — dict-heavy signatures
        dict_params = sum(
            1 for a in all_args
            if a.annotation and isinstance(a.annotation, ast.Subscript)
            and isinstance(a.annotation.value, ast.Name)
            and a.annotation.value.id == "dict"
        )
        if dict_params >= 3:
            self._smell(
                "Primitive Obsession", name, node.lineno,
                f"{dict_params} parameters typed as 'dict' — define structured models"
            )

        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    # ── imports (dead-import tracking) ────────────────────────────────────

    def visit_Import(self, node):
        for alias in node.names:
            bound = alias.asname or alias.name.split(".")[0]
            self._imported_names.add((bound, node.lineno))
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            if alias.name == "*":
                continue
            bound = alias.asname or alias.name
            self._imported_names.add((bound, node.lineno))
        self.generic_visit(node)

    def visit_Name(self, node):
        self._used_names.add(node.id)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name):
            self._used_names.add(node.value.id)
        self.generic_visit(node)

    def finalize_dead_imports(self):
        """Call after visiting the full tree to emit dead-import smells."""
        for name, lineno in self._imported_names:
            if name not in self._used_names and not name.startswith("_"):
                self._smell(
                    "Dead Import", name, lineno,
                    f"'{name}' is imported but never used"
                )


# ─────────────────────────────────────────────────────────────────────────────
# Duplication Detector
# ─────────────────────────────────────────────────────────────────────────────

def detect_duplication(
    files: list[Path],
    min_lines: int = 5,
    max_clusters: int = 60,
) -> list[DuplicationCluster]:
    """
    Find near-identical code blocks across files.

    Strategy: hash each N-line normalised block; blocks that appear in
    2+ distinct files form a duplication cluster.
    """
    block_map: dict[str, list[tuple[str, int, int]]] = defaultdict(list)

    for path in files:
        try:
            raw_lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        # Strip blank lines and comments for comparison
        clean: list[tuple[int, str]] = []
        for i, ln in enumerate(raw_lines, 1):
            stripped = ln.strip()
            if stripped and not stripped.startswith("#"):
                clean.append((i, stripped))

        for i in range(len(clean) - min_lines + 1):
            block = clean[i: i + min_lines]
            normalised = " | ".join(l for _, l in block)
            if len(normalised) < 80:
                continue   # too short to be meaningful
            h = hashlib.md5(normalised.encode()).hexdigest()
            start_line = block[0][0]
            end_line = block[-1][0]
            block_map[h].append((str(path), start_line, end_line))

    clusters: list[DuplicationCluster] = []
    seen: set[str] = set()

    for h, locs in block_map.items():
        # Must appear in at least 2 distinct files
        distinct_files = {f for f, _, _ in locs}
        if len(distinct_files) < 2:
            continue
        # Deduplicate by hash
        if h in seen:
            continue
        seen.add(h)

        # Build a human-readable preview from the first location
        first_file, first_start, first_end = locs[0]
        try:
            preview_lines = Path(first_file).read_text(
                encoding="utf-8", errors="ignore"
            ).splitlines()[first_start - 1: first_start + min_lines - 1]
            preview = "\n".join(preview_lines)[:300]
        except OSError:
            preview = "(preview unavailable)"

        clusters.append(DuplicationCluster(
            pattern_preview=preview,
            locations=locs[:10],   # cap per cluster
            block_size=min_lines,
        ))

    # Sort by number of affected files descending
    clusters.sort(key=lambda c: len({f for f, _, _ in c.locations}), reverse=True)
    return clusters[:max_clusters]


# ─────────────────────────────────────────────────────────────────────────────
# File collection
# ─────────────────────────────────────────────────────────────────────────────

_DEFAULT_SKIP = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".tox"}
_DEFAULT_TEST_PATTERNS = {"test_", "_test.", "/tests/", "/test/", "conftest"}


def collect_files(
    root: Path,
    exclude_patterns: list[str],
    skip_tests: bool,
) -> list[Path]:
    """Return all .py files under root, respecting exclusion rules."""
    files: list[Path] = []
    root_str = str(root)

    for py in root.rglob("*.py"):
        path_str = str(py)
        rel = path_str[len(root_str):]

        # Always skip cache / venv dirs
        if any(seg in py.parts for seg in _DEFAULT_SKIP):
            continue

        # Skip tests if requested
        if skip_tests and any(p in rel for p in _DEFAULT_TEST_PATTERNS):
            continue

        # User-supplied exclusions
        if any(pat.lower() in rel.lower() for pat in exclude_patterns):
            continue

        files.append(py)

    return sorted(files)


# ─────────────────────────────────────────────────────────────────────────────
# Per-file analysis
# ─────────────────────────────────────────────────────────────────────────────

def analyse_file(
    path: Path,
) -> tuple[list[ComplexityResult], list[CodeSmell]]:
    try:
        source = path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        print(f"  ⚠  Syntax error in {path}: {exc}", file=sys.stderr)
        return [], []
    except Exception as exc:
        print(f"  ⚠  Could not parse {path}: {exc}", file=sys.stderr)
        return [], []

    cc_visitor = ComplexityAnalyzer(str(path))
    cc_visitor.visit(tree)

    smell_visitor = SmellDetector(str(path), source)
    smell_visitor.visit(tree)
    smell_visitor.finalize_dead_imports()

    return cc_visitor.results, smell_visitor.smells


# ─────────────────────────────────────────────────────────────────────────────
# Severity helpers
# ─────────────────────────────────────────────────────────────────────────────

def cc_severity(cc: int) -> tuple[str, str]:
    """Return (label, css-class) for a CC score."""
    if cc <= 5:
        return "Low", "low"
    if cc <= 10:
        return "Medium", "medium"
    if cc <= 15:
        return "High", "high"
    return "Critical", "critical"


def smell_severity(smell_type: str) -> tuple[str, str]:
    mapping = {
        "Brain Method":        ("High",     "high"),
        "God Class":           ("Critical", "critical"),
        "Long Parameter List": ("Medium",   "medium"),
        "Primitive Obsession": ("Medium",   "medium"),
        "Tight Coupling":      ("High",     "high"),
        "Dead Import":         ("Low",      "low"),
        "Feature Envy":        ("Medium",   "medium"),
    }
    return mapping.get(smell_type, ("Low", "low"))


# ─────────────────────────────────────────────────────────────────────────────
# HTML report generator
# ─────────────────────────────────────────────────────────────────────────────

def _badge(label: str, css: str) -> str:
    icons = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
    return f'<span class="badge {css}">{icons.get(css, "")} {label}</span>'


def generate_html(
    root: Path,
    files: list[Path],
    complexity: list[ComplexityResult],
    smells: list[CodeSmell],
    duplicates: list[DuplicationCluster],
    top_n: int,
    title: str,
    output_path: Path,
) -> None:
    root_str = str(root)

    def rel(p: str) -> str:
        return p.replace(root_str, "").lstrip("/\\")

    # ── stats ──────────────────────────────────────────────────────────
    cc_critical = sum(1 for c in complexity if c.cc > 15)
    cc_high     = sum(1 for c in complexity if 11 <= c.cc <= 15)
    cc_medium   = sum(1 for c in complexity if 6 <= c.cc <= 10)
    cc_low      = sum(1 for c in complexity if c.cc <= 5)

    smell_counts: dict[str, int] = defaultdict(int)
    for s in smells:
        smell_counts[s.smell_type] += 1

    top_complex = sorted(complexity, key=lambda c: c.cc, reverse=True)[:top_n]

    # ── smell rows ─────────────────────────────────────────────────────
    smell_rows = ""
    for s in sorted(smells, key=lambda x: smell_severity(x.smell_type)[0]):
        sev_label, sev_css = smell_severity(s.smell_type)
        fix_html = f'<div class="fix">💡 {s.fix}</div>' if s.fix else ""
        smell_rows += f"""
        <tr>
          <td>{_badge(s.smell_type, sev_css)}</td>
          <td><code>{rel(s.file)}</code></td>
          <td><code>{s.entity}</code></td>
          <td>{s.line}</td>
          <td>{s.description}{fix_html}</td>
        </tr>"""

    # ── complexity rows ─────────────────────────────────────────────────
    cc_rows = ""
    for i, c in enumerate(top_complex, 1):
        sev_label, sev_css = cc_severity(c.cc)
        dp_str = ", ".join(
            f"{k}: {v}" for k, v in
            sorted(c.decision_points.items(), key=lambda x: -x[1])
        )
        class_prefix = f"{c.class_name}." if c.class_name else ""
        cc_rows += f"""
        <tr>
          <td>{i}</td>
          <td><code>{class_prefix}{c.function}()</code></td>
          <td><code>{rel(c.file)}</code></td>
          <td>{c.line}</td>
          <td><strong>{c.cc}</strong></td>
          <td>{_badge(sev_label, sev_css)}</td>
          <td><small>{dp_str}</small></td>
        </tr>"""

    # ── duplication rows ────────────────────────────────────────────────
    dup_rows = ""
    for i, d in enumerate(duplicates[:20], 1):
        files_html = "<br>".join(
            f"<code>{rel(f)}:{s}-{e}</code>"
            for f, s, e in d.locations[:5]
        )
        more = len(d.locations) - 5
        if more > 0:
            files_html += f"<br><small>…and {more} more</small>"
        preview = d.pattern_preview.replace("<", "&lt;").replace(">", "&gt;")
        dup_rows += f"""
        <tr>
          <td>{i}</td>
          <td>{files_html}</td>
          <td>{len({f for f,_,_ in d.locations})}</td>
          <td><pre class="preview">{preview}</pre></td>
        </tr>"""

    # ── priority fixes ─────────────────────────────────────────────────
    priority_items = ""
    priority = []
    # 1 — most complex function
    if top_complex:
        c = top_complex[0]
        priority.append((
            "critical",
            f"Refactor <code>{c.function}()</code> (CC={c.cc})",
            f"<code>{rel(c.file)}:{c.line}</code>",
            "This function has the highest cyclomatic complexity. "
            "Break it into smaller single-purpose functions, each with CC ≤ 10.",
        ))
    # 2 — god classes
    god_classes = [s for s in smells if s.smell_type == "God Class"]
    if god_classes:
        gc = god_classes[0]
        priority.append((
            "critical",
            f"Break up God Class <code>{gc.entity}</code>",
            f"<code>{rel(gc.file)}:{gc.line}</code>",
            f"{gc.description}. Apply Single Responsibility: extract cohesive method groups into focused services.",
        ))
    # 3 — top duplication
    if duplicates:
        d = duplicates[0]
        affected = len({f for f, _, _ in d.locations})
        priority.append((
            "high",
            f"Eliminate duplication across {affected} files",
            f"<code>{rel(duplicates[0].locations[0][0])}</code> + {affected-1} others",
            "Extract the repeated block into a shared utility function or base class.",
        ))
    # 4 — tight coupling
    tc_smells = [s for s in smells if s.smell_type == "Tight Coupling"]
    if tc_smells:
        priority.append((
            "high",
            f"Introduce dependency injection ({len(tc_smells)} locations)",
            f"<code>{rel(tc_smells[0].file)}:{tc_smells[0].line}</code> + {len(tc_smells)-1} others",
            "Replace direct instantiation of heavy dependencies with constructor injection "
            "to improve testability and reduce coupling.",
        ))
    # 5 — long parameter lists
    lp_smells = sorted(
        [s for s in smells if s.smell_type == "Long Parameter List"],
        key=lambda s: int(re.search(r"(\d+) param", s.description).group(1) if re.search(r"(\d+) param", s.description) else 0),
        reverse=True,
    )
    if lp_smells:
        lp = lp_smells[0]
        priority.append((
            "medium",
            f"Replace long parameter lists with parameter objects",
            f"<code>{rel(lp.file)}:{lp.line}</code>",
            f"Worst offender: <code>{lp.entity}</code> — {lp.description}. "
            "Define a Pydantic model or dataclass to group the parameters.",
        ))

    # Fill to 5 from brain methods if needed
    brain_methods = sorted(
        [s for s in smells if s.smell_type == "Brain Method"],
        key=lambda s: int(re.search(r"(\d+) lines", s.description).group(1) if re.search(r"(\d+) lines", s.description) else 0),
        reverse=True,
    )
    if len(priority) < 5 and brain_methods:
        bm = brain_methods[0]
        priority.append((
            "high",
            f"Shorten Brain Method <code>{bm.entity}()</code>",
            f"<code>{rel(bm.file)}:{bm.line}</code>",
            f"{bm.description}. Extract logical sections into well-named helper methods.",
        ))

    for rank, (sev_css, headline, location, detail) in enumerate(priority[:5], 1):
        sev_icons = {"critical": "🔴", "high": "🟠", "medium": "🟡"}
        priority_items += f"""
        <div class="priority-item">
          <div class="priority-rank">{sev_icons.get(sev_css,'•')} Priority {rank}</div>
          <h4>{headline}</h4>
          <p><strong>Location:</strong> {location}</p>
          <p>{detail}</p>
        </div>"""

    # ── bar chart data ──────────────────────────────────────────────────
    bar_max = max(cc_low, cc_medium, cc_high, cc_critical, 1)
    def bar_pct(v):
        return int(v / bar_max * 95)

    # ── full HTML ───────────────────────────────────────────────────────
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
        line-height:1.6;color:#333;background:#f5f7fa;padding:20px}}
  .wrap{{max-width:1400px;margin:0 auto;background:#fff;border-radius:8px;
         box-shadow:0 2px 8px rgba(0,0,0,.12);overflow:hidden}}
  header{{background:linear-gradient(135deg,#667eea,#764ba2);color:#fff;padding:40px;text-align:center}}
  header h1{{font-size:2.2em;margin-bottom:8px}}
  header p{{opacity:.88}}
  .meta{{font-size:.85em;margin-top:10px;opacity:.75}}
  .summary{{background:#f8f9fa;padding:30px;border-bottom:3px solid #e9ecef}}
  .summary h2{{color:#495057;margin-bottom:18px;font-size:1.7em}}
  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:16px;margin-top:18px}}
  .stat{{background:#fff;padding:18px;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.09);text-align:center}}
  .stat-n{{font-size:2.3em;font-weight:700;margin:8px 0}}
  .stat-l{{color:#6c757d;font-size:.8em;text-transform:uppercase;letter-spacing:1px}}
  .c-red{{color:#dc3545}}.c-orange{{color:#fd7e14}}.c-yellow{{color:#856404}}
  .c-green{{color:#28a745}}.c-blue{{color:#0056b3}}
  .content{{padding:36px}}
  .section{{margin-bottom:50px}}
  .section h2{{color:#495057;font-size:1.8em;padding-bottom:10px;
               border-bottom:3px solid #667eea;margin-bottom:18px}}
  .section h3{{color:#6c757d;font-size:1.2em;margin:22px 0 12px}}
  table{{width:100%;border-collapse:collapse;box-shadow:0 1px 4px rgba(0,0,0,.09);
         margin:16px 0;font-size:.93em}}
  thead{{background:#667eea;color:#fff}}
  th,td{{padding:10px 13px;text-align:left;vertical-align:top}}
  th{{font-size:.8em;text-transform:uppercase;letter-spacing:.5px;cursor:pointer}}
  th:hover{{background:#5a6ad5}}
  tbody tr{{border-bottom:1px solid #dee2e6}}
  tbody tr:hover{{background:#f1f3ff}}
  tbody tr:nth-child(even){{background:#f8f9fa}}
  tbody tr:nth-child(even):hover{{background:#eaecff}}
  code{{font-family:'Courier New',monospace;background:#f0f0f0;
        padding:1px 5px;border-radius:3px;font-size:.88em;color:#5a00a0}}
  pre.preview{{font-family:'Courier New',monospace;font-size:.8em;
               background:#f8f9fa;border-left:3px solid #667eea;
               padding:8px;white-space:pre-wrap;word-break:break-all;
               max-height:100px;overflow:auto}}
  .badge{{display:inline-block;padding:3px 10px;border-radius:10px;
          font-size:.78em;font-weight:600;white-space:nowrap}}
  .badge.critical{{background:#dc3545;color:#fff}}
  .badge.high{{background:#fd7e14;color:#fff}}
  .badge.medium{{background:#ffc107;color:#333}}
  .badge.low{{background:#28a745;color:#fff}}
  .fix{{margin-top:6px;background:#e7f3ff;border-left:3px solid #0056b3;
        padding:7px 10px;border-radius:3px;font-size:.88em;color:#004085}}
  .chart{{background:#fff;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.09);
          padding:22px;margin:20px 0}}
  .bar-row{{display:flex;align-items:center;margin:10px 0;gap:10px}}
  .bar-label{{width:130px;font-size:.88em;color:#495057;text-align:right;flex-shrink:0}}
  .bar-track{{flex:1;background:#e9ecef;border-radius:4px;height:26px;overflow:hidden}}
  .bar-fill{{height:100%;border-radius:4px;display:flex;align-items:center;
             padding-left:8px;color:#fff;font-size:.82em;font-weight:600;
             min-width:30px;transition:width .3s}}
  .bar-fill.low{{background:#28a745}}
  .bar-fill.medium{{background:#ffc107;color:#333}}
  .bar-fill.high{{background:#fd7e14}}
  .bar-fill.critical{{background:#dc3545}}
  .priority-box{{background:#fffbea;border:2px solid #ffc107;
                 padding:26px;border-radius:8px;margin:28px 0}}
  .priority-box h2{{color:#856404;border-bottom:2px solid #ffc107}}
  .priority-item{{background:#fff;border-radius:6px;padding:16px;
                  margin:14px 0;box-shadow:0 1px 4px rgba(0,0,0,.08)}}
  .priority-rank{{font-size:.8em;font-weight:700;color:#888;
                  text-transform:uppercase;margin-bottom:4px}}
  .priority-item h4{{color:#333;margin-bottom:8px;font-size:1.05em}}
  .toc{{background:#f8f9fa;padding:18px;border:1px solid #dee2e6;
        border-radius:8px;margin:0 0 28px}}
  .toc ul{{list-style:none;margin-top:10px}}
  .toc li{{padding:6px 0}}
  .toc a{{color:#667eea;text-decoration:none;font-weight:500}}
  .toc a:hover{{text-decoration:underline}}
  footer{{background:#f8f9fa;padding:24px;text-align:center;
          color:#6c757d;border-top:1px solid #dee2e6;font-size:.9em}}
  @media(max-width:768px){{
    .stats{{grid-template-columns:1fr 1fr}}
    header h1{{font-size:1.5em}}
    .content{{padding:18px}}
  }}
</style>
</head>
<body>
<div class="wrap">

<header>
  <h1>📊 {title}</h1>
  <p>Python Static Analysis — Cyclomatic Complexity · Code Duplication · Code Smells</p>
  <p class="meta">Root: <code style="background:rgba(255,255,255,.2);border-radius:4px;padding:2px 6px">{root_str}</code>
     &nbsp;·&nbsp; Generated: {datetime.now().strftime("%B %d, %Y %H:%M")}</p>
</header>

<!-- EXECUTIVE SUMMARY -->
<div class="summary">
  <h2>Executive Summary</h2>
  <div class="stats">
    <div class="stat"><div class="stat-l">Files Scanned</div>
      <div class="stat-n c-blue">{len(files)}</div></div>
    <div class="stat"><div class="stat-l">Functions Analyzed</div>
      <div class="stat-n c-blue">{len(complexity)}</div></div>
    <div class="stat"><div class="stat-l">🔴 Critical CC</div>
      <div class="stat-n c-red">{cc_critical}</div></div>
    <div class="stat"><div class="stat-l">🟠 High CC</div>
      <div class="stat-n c-orange">{cc_high}</div></div>
    <div class="stat"><div class="stat-l">Code Smells</div>
      <div class="stat-n c-orange">{len(smells)}</div></div>
    <div class="stat"><div class="stat-l">Dup Clusters</div>
      <div class="stat-n c-yellow">{len(duplicates)}</div></div>
  </div>

  <div class="chart">
    <strong>Cyclomatic Complexity Distribution</strong>
    <div class="bar-row">
      <div class="bar-label">🟢 Low (1–5)</div>
      <div class="bar-track"><div class="bar-fill low" style="width:{bar_pct(cc_low)}%">{cc_low} functions</div></div>
    </div>
    <div class="bar-row">
      <div class="bar-label">🟡 Medium (6–10)</div>
      <div class="bar-track"><div class="bar-fill medium" style="width:{bar_pct(cc_medium)}%">{cc_medium} functions</div></div>
    </div>
    <div class="bar-row">
      <div class="bar-label">🟠 High (11–15)</div>
      <div class="bar-track"><div class="bar-fill high" style="width:{bar_pct(cc_high)}%">{cc_high} functions</div></div>
    </div>
    <div class="bar-row">
      <div class="bar-label">🔴 Critical (16+)</div>
      <div class="bar-track"><div class="bar-fill critical" style="width:{bar_pct(cc_critical)}%">{cc_critical} functions</div></div>
    </div>
  </div>
</div>

<div class="content">

  <!-- TOC -->
  <div class="toc">
    <strong>📑 Contents</strong>
    <ul>
      <li><a href="#complexity">1 · Cyclomatic Complexity (Top {top_n})</a></li>
      <li><a href="#duplication">2 · Code Duplication</a></li>
      <li><a href="#smells">3 · Code Smells</a></li>
      <li><a href="#priorities">4 · Top 5 Priority Fixes</a></li>
    </ul>
  </div>

  <!-- 1 COMPLEXITY -->
  <div id="complexity" class="section">
    <h2>1 · Cyclomatic Complexity</h2>
    <p>CC = number of decision points + 1.
       Decision points: <code>if / elif / else</code>, <code>for</code>, <code>while</code>,
       <code>except</code>, <code>assert</code>, <code>and/or</code>, ternary, comprehension conditions.</p>
    <h3>Top {top_n} Most Complex Functions</h3>
    <table id="cc-table">
      <thead>
        <tr>
          <th>#</th><th>Function</th><th>File</th><th>Line</th>
          <th>CC</th><th>Severity</th><th>Decision Points Breakdown</th>
        </tr>
      </thead>
      <tbody>
        {cc_rows}
      </tbody>
    </table>
    <p style="margin-top:10px;font-size:.9em;color:#6c757d">
      Showing top {top_n} of {len(complexity)} analyzed functions.
      {sum(1 for c in complexity if c.cc > 15)} function(s) exceed the Critical threshold (CC&gt;15).
    </p>
  </div>

  <!-- 2 DUPLICATION -->
  <div id="duplication" class="section">
    <h2>2 · Code Duplication</h2>
    <p>Identical or near-identical blocks found across 2+ files. Showing top 20 clusters.</p>
    <table id="dup-table">
      <thead>
        <tr><th>#</th><th>Locations</th><th>Files Affected</th><th>Block Preview</th></tr>
      </thead>
      <tbody>
        {dup_rows if dup_rows else "<tr><td colspan='4' style='text-align:center;color:#28a745'>✅ No significant duplication detected.</td></tr>"}
      </tbody>
    </table>
  </div>

  <!-- 3 SMELLS -->
  <div id="smells" class="section">
    <h2>3 · Code Smells</h2>
    <table id="smells-table">
      <thead>
        <tr><th>Type</th><th>File</th><th>Class / Function</th><th>Line</th><th>Details &amp; Fix</th></tr>
      </thead>
      <tbody>
        {smell_rows if smell_rows else "<tr><td colspan='5' style='text-align:center;color:#28a745'>✅ No code smells detected.</td></tr>"}
      </tbody>
    </table>

    <h3>Smell Summary</h3>
    <table style="max-width:500px">
      <thead><tr><th>Smell Type</th><th>Count</th><th>Severity</th></tr></thead>
      <tbody>
        {"".join(
            f"<tr><td>{t}</td><td>{n}</td><td>{_badge(*smell_severity(t))}</td></tr>"
            for t, n in sorted(smell_counts.items(), key=lambda x: -x[1])
        )}
      </tbody>
    </table>
  </div>

  <!-- 4 PRIORITIES -->
  <div id="priorities" class="priority-box">
    <h2>🎯 Top 5 Priority Fixes</h2>
    {priority_items}
  </div>

</div><!-- /content -->

<footer>
  <strong>{title}</strong><br>
  {len(files)} files · {len(complexity)} functions · {len(smells)} smells · {len(duplicates)} dup clusters<br>
  Generated {datetime.now().strftime("%B %d, %Y %H:%M")} by run_analysis.py
</footer>
</div><!-- /wrap -->

<script>
document.querySelectorAll("table").forEach(tbl => {{
  tbl.querySelectorAll("thead th").forEach((th, col) => {{
    th.addEventListener("click", () => {{
      const rows = Array.from(tbl.querySelectorAll("tbody tr"));
      const asc = th.dataset.asc !== "true";
      th.dataset.asc = asc;
      rows.sort((a, b) => {{
        const av = a.cells[col]?.innerText.trim() || "";
        const bv = b.cells[col]?.innerText.trim() || "";
        const an = parseFloat(av), bn = parseFloat(bv);
        if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
        return asc ? av.localeCompare(bv) : bv.localeCompare(av);
      }});
      rows.forEach(r => tbl.querySelector("tbody").appendChild(r));
    }});
  }});
}});
</script>
</body>
</html>"""

    output_path.write_text(html, encoding="utf-8")
    print(f"\n✅ HTML report saved → {output_path}")


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Python Static Analysis Toolkit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 run_analysis.py /path/to/project
  python3 run_analysis.py /path/to/project --skip-tests
  python3 run_analysis.py /path/to/project --exclude v2 --exclude migrations --skip-tests
  python3 run_analysis.py /path/to/project --output my_report.html --title "My Project"
  python3 run_analysis.py /path/to/project --top-n 20 --min-dup-lines 6
        """,
    )
    p.add_argument("path", help="Root directory of the Python codebase to analyse")
    p.add_argument(
        "--exclude", metavar="PATTERN", action="append", default=[],
        help="Exclude files/dirs whose path contains PATTERN (repeatable)",
    )
    p.add_argument(
        "--skip-tests", action="store_true",
        help="Auto-skip test files (test_*.py, conftest.py, /tests/ dirs)",
    )
    p.add_argument(
        "--output", metavar="FILE", default="static_analysis_report.html",
        help="Output HTML filename (default: static_analysis_report.html)",
    )
    p.add_argument(
        "--top-n", type=int, default=10, metavar="N",
        help="Number of top complex functions to list (default: 10)",
    )
    p.add_argument(
        "--min-dup-lines", type=int, default=5, metavar="N",
        help="Minimum block size for duplication detection (default: 5)",
    )
    p.add_argument(
        "--title", metavar="TEXT", default="Static Analysis Report",
        help='Report title (default: "Static Analysis Report")',
    )
    return p


def main():
    parser = build_parser()
    args = parser.parse_args()

    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"❌ Path does not exist or is not a directory: {root}", file=sys.stderr)
        sys.exit(1)

    output = Path(args.output)
    if not output.is_absolute():
        output = Path(__file__).parent / output

    print(f"\n🔍 Analysing: {root}")
    if args.exclude:
        print(f"   Excluding patterns: {', '.join(args.exclude)}")
    if args.skip_tests:
        print("   Skipping test files")
    print()

    files = collect_files(root, args.exclude, args.skip_tests)
    print(f"📂 {len(files)} Python files found\n")
    if not files:
        print("❌ No Python files found. Check the path and exclusion patterns.", file=sys.stderr)
        sys.exit(1)

    all_cc: list[ComplexityResult] = []
    all_smells: list[CodeSmell] = []

    for i, f in enumerate(files, 1):
        cc, smells = analyse_file(f)
        all_cc.extend(cc)
        all_smells.extend(smells)
        if i % 20 == 0 or i == len(files):
            print(f"  [{i}/{len(files)}] analysed …")

    print("\n🔁 Detecting code duplication …")
    duplicates = detect_duplication(files, min_lines=args.min_dup_lines)

    cc_critical = sum(1 for c in all_cc if c.cc > 15)
    print(f"\n{'='*60}")
    print(f"  Files analysed  : {len(files)}")
    print(f"  Functions found : {len(all_cc)}")
    print(f"  Critical CC(>15): {cc_critical}")
    print(f"  Code smells     : {len(all_smells)}")
    print(f"  Dup clusters    : {len(duplicates)}")
    print(f"{'='*60}")

    if all_cc:
        top = sorted(all_cc, key=lambda c: c.cc, reverse=True)[:5]
        print("\n  Top 5 complex functions:")
        for c in top:
            r = str(c.file).replace(str(root), "").lstrip("/\\")
            print(f"    CC={c.cc:3d}  {r}:{c.line}  {c.function}()")

    print(f"\n📄 Generating HTML report …")
    generate_html(
        root=root,
        files=files,
        complexity=sorted(all_cc, key=lambda c: c.cc, reverse=True),
        smells=all_smells,
        duplicates=duplicates,
        top_n=args.top_n,
        title=args.title,
        output_path=output,
    )


if __name__ == "__main__":
    main()
