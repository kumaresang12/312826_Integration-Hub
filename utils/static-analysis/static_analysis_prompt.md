Perform a thorough static analysis of this Python codebase- /Users/raksha.ramkumar/Desktop/312826_Integration-Hub and generate a detailed HTML report. Start with the core business logic, skip test files and migrations. Skip the /Users/raksha.ramkumar/Desktop/312826_Integration-Hub/src/integration_hub/v2 folder as it is old,unused code

Do not execute any code — only read and analyze the source files.

Analyze every .py file and cover these three areas:

---

## 1. CYCLOMATIC COMPLEXITY
For each function/method:
- Count the number of decision points (if, elif, else, for, while, except, case, and, or, not, 
  assert, comprehensions with conditions)
- Cyclomatic Complexity = decision points + 1
- Flag as:
    - LOW (1–5): Simple, easy to test
    - MEDIUM (6–10): Moderate complexity, consider refactoring
    - HIGH (11–15): Hard to test, prioritize refactoring
    - CRITICAL (16+): Must refactor — untestable and fragile

List the top 10 most complex functions with: file path, function name, CC score, and the 
specific decision points driving the score.

---

## 2. CODE DUPLICATION
Scan for:
- Identical or near-identical code blocks (5+ lines) appearing in 2+ locations
- Same logic reimplemented with different variable names
- Repeated conditionals or validation patterns
- Copy-pasted exception handling or data transformation blocks

For each duplicate cluster: show the file(s) and line range(s), the duplicated pattern, 
and a suggested DRY fix (e.g., extract to utility function, base class, or decorator).

---

## 3. CODE SMELLS
Check for these specific anti-patterns:

a) Brain Methods — functions over 30 lines OR doing more than one conceptual thing
b) God Classes — classes with more than 10 methods or responsibilities spanning multiple concerns
c) Long Parameter Lists — functions with 5+ parameters (especially without defaults)
d) Feature Envy — methods that use another class's data/methods more than their own
e) Dead Code — unused imports, variables, functions, or unreachable branches
f) Primitive Obsession — passing raw dicts/strings/ints where a dataclass or enum should be used
g) Tight Coupling — classes that directly instantiate their dependencies instead of receiving them

For each smell: file, class/function name, what was detected, and a concrete fix suggestion.

---

## OUTPUT FORMAT
Generate a self-contained HTML file named `static_analysis_report.html` with:
- An executive summary at the top (total files scanned, total issues by category and severity)
- A color-coded severity system: 🔴 Critical, 🟠 High, 🟡 Medium, 🟢 Low
- One section per category above with a sortable findings table
- A "Top 5 Priority Fixes" section at the end — the highest-impact issues to address first
- Clean styling (no external dependencies, all CSS inline)

Be precise: include file paths and line numbers for every finding.