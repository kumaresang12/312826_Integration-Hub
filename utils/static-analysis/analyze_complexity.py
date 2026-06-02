#!/usr/bin/env python3
"""
Comprehensive code analysis tool for cyclomatic complexity, code smells, and duplication.
"""

import ast
import json
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Set, Any


@dataclass
class ComplexityResult:
    file: str
    function: str
    line: int
    cc: int
    decision_points: Dict[str, int]


@dataclass
class CodeSmell:
    type: str
    file: str
    function: str
    line: int
    description: str


@dataclass
class DuplicationCluster:
    pattern: str
    files: List[str]
    line_ranges: List[str]


class CyclomaticComplexityAnalyzer(ast.NodeVisitor):
    """Calculate cyclomatic complexity for functions"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.results: List[ComplexityResult] = []
        self.current_function = None
        self.current_function_line = 0
        self.decision_points = defaultdict(int)
        
    def visit_FunctionDef(self, node):
        # Save previous context
        prev_func = self.current_function
        prev_line = self.current_function_line
        prev_points = self.decision_points
        
        # Start new function analysis
        self.current_function = node.name
        self.current_function_line = node.lineno
        self.decision_points = defaultdict(int)
        
        # Visit function body
        self.generic_visit(node)
        
        # Calculate CC (decision points + 1)
        total_points = sum(self.decision_points.values())
        cc = total_points + 1
        
        # Store result
        self.results.append(ComplexityResult(
            file=self.file_path,
            function=node.name,
            line=node.lineno,
            cc=cc,
            decision_points=dict(self.decision_points)
        ))
        
        # Restore previous context
        self.current_function = prev_func
        self.current_function_line = prev_line
        self.decision_points = prev_points
        
    visit_AsyncFunctionDef = visit_FunctionDef
    
    def visit_If(self, node):
        if self.current_function:
            self.decision_points['if'] += 1
        self.generic_visit(node)
        
    def visit_While(self, node):
        if self.current_function:
            self.decision_points['while'] += 1
        self.generic_visit(node)
        
    def visit_For(self, node):
        if self.current_function:
            self.decision_points['for'] += 1
        self.generic_visit(node)
        
    def visit_ExceptHandler(self, node):
        if self.current_function:
            self.decision_points['except'] += 1
        self.generic_visit(node)
        
    def visit_BoolOp(self, node):
        if self.current_function:
            # Count 'and' and 'or' operators
            if isinstance(node.op, ast.And):
                self.decision_points['and'] += len(node.values) - 1
            elif isinstance(node.op, ast.Or):
                self.decision_points['or'] += len(node.values) - 1
        self.generic_visit(node)
        
    def visit_IfExp(self, node):  # Ternary operator
        if self.current_function:
            self.decision_points['ternary'] += 1
        self.generic_visit(node)
        
    def visit_comprehension(self, node):
        if self.current_function:
            self.decision_points['comprehension'] += 1
            # Count conditions in comprehensions
            for if_clause in node.ifs:
                self.decision_points['comprehension_if'] += 1
        self.generic_visit(node)


class CodeSmellDetector(ast.NodeVisitor):
    """Detect code smells"""
    
    def __init__(self, file_path: str, source_lines: List[str]):
        self.file_path = file_path
        self.source_lines = source_lines
        self.smells: List[CodeSmell] = []
        self.current_class = None
        self.class_methods = defaultdict(int)
        self.imports = set()
        self.used_names = set()
        
    def visit_ClassDef(self, node):
        prev_class = self.current_class
        self.current_class = node.name
        
        # Count methods
        methods = [n for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        method_count = len(methods)
        
        # God Class smell
        if method_count > 10:
            self.smells.append(CodeSmell(
                type="God Class",
                file=self.file_path,
                function=node.name,
                line=node.lineno,
                description=f"Class has {method_count} methods (threshold: 10)"
            ))
        
        self.generic_visit(node)
        self.current_class = prev_class
        
    def visit_FunctionDef(self, node):
        # Brain Method smell (long functions)
        func_lines = node.end_lineno - node.lineno + 1 if hasattr(node, 'end_lineno') else 0
        if func_lines > 30:
            self.smells.append(CodeSmell(
                type="Brain Method",
                file=self.file_path,
                function=node.name,
                line=node.lineno,
                description=f"Function has {func_lines} lines (threshold: 30)"
            ))
        
        # Long Parameter List smell
        param_count = len(node.args.args) + len(node.args.kwonlyargs)
        if param_count > 5:
            self.smells.append(CodeSmell(
                type="Long Parameter List",
                file=self.file_path,
                function=node.name,
                line=node.lineno,
                description=f"Function has {param_count} parameters (threshold: 5)"
            ))
        
        self.generic_visit(node)
        
    visit_AsyncFunctionDef = visit_FunctionDef
    
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.add(alias.name)
        self.generic_visit(node)
        
    def visit_ImportFrom(self, node):
        for alias in node.names:
            self.imports.add(alias.name)
        self.generic_visit(node)
        
    def visit_Name(self, node):
        self.used_names.add(node.id)
        self.generic_visit(node)


def analyze_file(file_path: Path) -> tuple[List[ComplexityResult], List[CodeSmell]]:
    """Analyze a single Python file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
            source_lines = source.split('\n')
        
        tree = ast.parse(source, filename=str(file_path))
        
        # Complexity analysis
        cc_analyzer = CyclomaticComplexityAnalyzer(str(file_path))
        cc_analyzer.visit(tree)
        
        # Code smell detection
        smell_detector = CodeSmellDetector(str(file_path), source_lines)
        smell_detector.visit(tree)
        
        return cc_analyzer.results, smell_detector.smells
        
    except SyntaxError as e:
        print(f"Syntax error in {file_path}: {e}")
        return [], []
    except Exception as e:
        print(f"Error analyzing {file_path}: {e}")
        return [], []


def find_duplicates(files: List[Path]) -> List[DuplicationCluster]:
    """Find duplicate code patterns across files"""
    clusters = []
    code_blocks = defaultdict(list)
    
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Extract 5+ line blocks
            for i in range(len(lines) - 4):
                block = ''.join(lines[i:i+5])
                # Normalize whitespace for comparison
                normalized = ' '.join(block.split())
                if len(normalized) > 50:  # Skip trivial blocks
                    code_blocks[normalized].append((str(file_path), i+1, i+5))
        except Exception as e:
            print(f"Error reading {file_path} for duplication: {e}")
    
    # Find duplicates
    for pattern, locations in code_blocks.items():
        if len(locations) > 1:
            files = [loc[0] for loc in locations]
            ranges = [f"{loc[0]}:{loc[1]}-{loc[2]}" for loc in locations]
            clusters.append(DuplicationCluster(
                pattern=pattern[:100] + "...",
                files=files,
                line_ranges=ranges
            ))
    
    return clusters


def main():
    """Main analysis entry point"""
    base_dir = Path("/Users/raksha.ramkumar/Desktop/312826_Integration-Hub/src/reinvention_ai_integration_hub")
    
    # Find all Python files
    all_files = []
    for py_file in base_dir.rglob("*.py"):
        # Exclude tests, v2, migrations, __pycache__
        path_str = str(py_file)
        if any(x in path_str for x in ['test_', '/tests/', '/v2/', 'migration', '__pycache__']):
            continue
        all_files.append(py_file)
    
    print(f"Analyzing {len(all_files)} Python files...")
    
    all_complexity = []
    all_smells = []
    
    # Analyze each file
    for i, file_path in enumerate(all_files, 1):
        if i % 10 == 0:
            print(f"Progress: {i}/{len(all_files)} files analyzed")
        
        complexity, smells = analyze_file(file_path)
        all_complexity.extend(complexity)
        all_smells.extend(smells)
    
    # Find duplications
    print("Analyzing code duplication...")
    duplicates = find_duplicates(all_files)
    
    # Generate report
    report = {
        "files_analyzed": [str(f) for f in all_files],
        "complexity_findings": [
            {
                "file": c.file,
                "function": c.function,
                "line": c.line,
                "cc": c.cc,
                "decision_points": c.decision_points
            }
            for c in sorted(all_complexity, key=lambda x: x.cc, reverse=True)
        ],
        "duplication_clusters": [
            {
                "pattern": d.pattern,
                "files": d.files,
                "line_ranges": d.line_ranges
            }
            for d in duplicates[:50]  # Top 50
        ],
        "code_smells": [
            {
                "type": s.type,
                "file": s.file,
                "function": s.function,
                "line": s.line,
                "description": s.description
            }
            for s in all_smells
        ]
    }
    
    # Save report
    output_path = Path("/Users/raksha.ramkumar/Desktop/312826_Integration-Hub/code_analysis_report.json")
    with open(output_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n✅ Analysis complete!")
    print(f"Files analyzed: {len(all_files)}")
    print(f"Complexity findings: {len(all_complexity)}")
    print(f"Code smells: {len(all_smells)}")
    print(f"Duplication clusters: {len(duplicates)}")
    print(f"\nReport saved to: {output_path}")
    
    # Print summary statistics
    print("\n" + "="*60)
    print("HIGH COMPLEXITY FUNCTIONS (CC > 10):")
    print("="*60)
    high_cc = [c for c in all_complexity if c.cc > 10]
    for c in sorted(high_cc, key=lambda x: x.cc, reverse=True)[:20]:
        rel_path = c.file.replace(str(base_dir), '')
        print(f"  CC={c.cc:2d} | {rel_path}:{c.line} | {c.function}()")
    
    print("\n" + "="*60)
    print("CODE SMELLS BY TYPE:")
    print("="*60)
    smell_counts = defaultdict(int)
    for s in all_smells:
        smell_counts[s.type] += 1
    for smell_type, count in sorted(smell_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {smell_type}: {count}")
    
    print("\n" + "="*60)
    print("TOP DUPLICATION PATTERNS:")
    print("="*60)
    for i, d in enumerate(duplicates[:10], 1):
        print(f"  {i}. Found in {len(d.files)} files")
        for loc in d.line_ranges[:3]:
            print(f"     - {loc}")


if __name__ == "__main__":
    main()
