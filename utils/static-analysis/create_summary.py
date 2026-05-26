#!/usr/bin/env python3
import json
from collections import defaultdict

with open('/Users/raksha.ramkumar/Desktop/312826_Integration-Hub/code_analysis_report.json', 'r') as f:
    data = json.load(f)

print("=" * 100)
print("COMPREHENSIVE CODE ANALYSIS REPORT")
print("=" * 100)
print()

# Summary stats
print(f"📊 Files analyzed: {len(data['files_analyzed'])}")
print(f"📊 Functions analyzed: {len(data['complexity_findings'])}")
print(f"📊 Code smells found: {len(data['code_smells'])}")
print(f"📊 Duplication clusters: {len(data['duplication_clusters'])}")
print()

# Complexity distribution
cc_ranges = defaultdict(int)
for item in data['complexity_findings']:
    cc = item['cc']
    if cc <= 5:
        cc_ranges['1-5 (Low)'] += 1
    elif cc <= 10:
        cc_ranges['6-10 (Moderate)'] += 1
    elif cc <= 20:
        cc_ranges['11-20 (High)'] += 1
    elif cc <= 30:
        cc_ranges['21-30 (Very High)'] += 1
    else:
        cc_ranges['30+ (Critical)'] += 1

print("=" * 100)
print("CYCLOMATIC COMPLEXITY DISTRIBUTION")
print("=" * 100)
for range_name in ['1-5 (Low)', '6-10 (Moderate)', '11-20 (High)', '21-30 (Very High)', '30+ (Critical)']:
    count = cc_ranges[range_name]
    pct = (count / len(data['complexity_findings']) * 100) if data['complexity_findings'] else 0
    print(f"  {range_name:20s}: {count:4d} functions ({pct:5.1f}%)")

print()
print("=" * 100)
print("TOP 30 MOST COMPLEX FUNCTIONS (CRITICAL)")
print("=" * 100)
for i, item in enumerate(data['complexity_findings'][:30], 1):
    file = item['file'].split('reinvention_ai_integration_hub/')[-1]
    dp_str = ', '.join([f"{k}:{v}" for k, v in sorted(item['decision_points'].items(), key=lambda x: -x[1])[:3]])
    print(f"{i:2d}. CC={item['cc']:3d} | {file}:{item['line']} | {item['function']}()")
    if dp_str:
        print(f"    Decision points: {dp_str}")

print()
print("=" * 100)
print("CODE SMELLS SUMMARY")
print("=" * 100)

smell_counts = defaultdict(int)
for smell in data['code_smells']:
    smell_counts[smell['type']] += 1

for smell_type, count in sorted(smell_counts.items(), key=lambda x: -x[1]):
    print(f"  {smell_type:25s}: {count:3d} occurrences")

print()
print("=" * 100)
print("GOD CLASSES (> 10 methods)")
print("=" * 100)
god_classes = [s for s in data['code_smells'] if s['type'] == 'God Class']
for i, smell in enumerate(god_classes, 1):
    file = smell['file'].split('reinvention_ai_integration_hub/')[-1]
    print(f"{i:2d}. {file}:{smell['line']} | {smell['function']} - {smell['description']}")

print()
print("=" * 100)
print("BRAIN METHODS - TOP 20 (Functions > 30 lines)")
print("=" * 100)
brain_methods = [s for s in data['code_smells'] if s['type'] == 'Brain Method']
for i, smell in enumerate(brain_methods[:20], 1):
    file = smell['file'].split('reinvention_ai_integration_hub/')[-1]
    print(f"{i:2d}. {file}:{smell['line']} | {smell['function']}() - {smell['description']}")

print()
print("=" * 100)
print("LONG PARAMETER LISTS - TOP 20 (> 5 parameters)")
print("=" * 100)
long_params = [s for s in data['code_smells'] if s['type'] == 'Long Parameter List']
for i, smell in enumerate(long_params[:20], 1):
    file = smell['file'].split('reinvention_ai_integration_hub/')[-1]
    print(f"{i:2d}. {file}:{smell['line']} | {smell['function']}() - {smell['description']}")

print()
print("=" * 100)
print("KEY RECOMMENDATIONS")
print("=" * 100)
print("1. CRITICAL: Refactor chat_completion_stream() (CC=221) - extract methods")
print("2. HIGH: Break down large functions with CC > 30 into smaller units")
print("3. MEDIUM: Address God Classes by extracting responsibilities")
print("4. MEDIUM: Reduce long parameter lists using parameter objects/dataclasses")
print("5. LOW: Review and consolidate duplicate code patterns")
print()
print("Full JSON report available at: code_analysis_report.json")
print("=" * 100)
