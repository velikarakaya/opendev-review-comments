#!/usr/bin/env python3
"""Rules that sort the files of a change, proposed for approval (analysis plan, H1, H3a).

Run directly, it prints what each rule matches in the first patch set of the changes
in the primary analysis. It reads no comment counts.
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

REVISIONS = Path("data/raw/november/revisions")
CHANGES = Path("data/november/changes.csv")
SPECIAL = {"/COMMIT_MSG", "/MERGE_LIST", "/PATCHSET_LEVEL"}  # Gerrit's own, not files

# H1: generated or vendored files, left out of the size measures.
GENERATED = {
    "translations": re.compile(r"\.pot?$"),
    "lock files": re.compile(
        r"(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Pipfile\.lock"
        r"|uv\.lock|Cargo\.lock|go\.sum|Gemfile\.lock|composer\.lock)$"),
    "generated code": re.compile(r"_pb2(?:_grpc)?\.pyi?$|\.min\.(?:js|css)$|(?:^|/)generated/"),
    "vendor folders": re.compile(r"(?:^|/)(?:vendor|third_party|node_modules)/"),
}

# H3a: test files. A folder named test or tests, a file name starting with test_ or
# ending with _test before its extension, or a Django test module named tests.py.
TEST_FILE = re.compile(
    r"(?:^|/)tests?/|(?:^|/)test_[^/]*$|_test(?:\.[^/.]+)?$|(?:^|/)tests\.py$")

# H3a: a change touches no code if every file is documentation, YAML or a release note.
DOCS = r"(?:^|/)releasenotes/|(?:^|/)(?:doc|docs|api-ref)/|\.(?:rst|md|txt)$"
NOT_CODE = re.compile(DOCS + r"|\.ya?ml$")
# Sensitivity: YAML counts as code, so only documentation and release notes do not.
NOT_CODE_YAML_AS_CODE = re.compile(DOCS)


def touches_no_code(paths, yaml_is_code=False):
    """Return True if no human-authored code file is touched (including empty or generated-only)."""
    rule = NOT_CODE_YAML_AS_CODE if yaml_is_code else NOT_CODE
    relevant = [p for p in paths if not generated_kind(p)]
    return all(rule.search(p) for p in relevant)


def generated_kind(path):
    return next((kind for kind, rule in GENERATED.items() if rule.search(path)), "")


def files_of(number, which=0):
    """Files of the first (0) or final (-1) patch set, without Gerrit's own entries."""
    revisions = json.loads((REVISIONS / f"{number}.json").read_text(encoding="utf-8"))
    files = revisions[which]["files"]
    return {path: info for path, info in files.items() if path not in SPECIAL}


def lines(info):
    return info.get("lines_inserted", 0) + info.get("lines_deleted", 0)


def report(which):
    with CHANGES.open(newline="", encoding="utf-8") as handle:
        numbers = [int(r["change"]) for r in csv.DictReader(handle) if not r["excluded"]]
    gen_changes, gen_lines, gen_examples = collections.Counter(), collections.Counter(), {}
    test_changes, no_code, total_lines, examples = 0, [], 0, collections.defaultdict(set)
    near_misses, no_code_yaml_as_code = collections.Counter(), 0
    near = re.compile(r"(?:^|/)(?:functional|unit|testing|tempest|spec|specs)/|test|spec\.",
                      re.I)
    for number in numbers:
        files = files_of(number, which)
        total_lines += sum(lines(i) for i in files.values())
        kinds = set()
        for path, info in files.items():
            kind = generated_kind(path)
            if kind:
                kinds.add(kind)
                gen_lines[kind] += lines(info)
                gen_examples.setdefault(kind, []).append(path)
            if TEST_FILE.search(path):
                examples["test"].add(path)
            elif near.search(path):
                near_misses[re.sub(r"\d+", "N", path)] += 1
        for kind in kinds:
            gen_changes[kind] += 1
        test_changes += any(TEST_FILE.search(p) for p in files)
        if touches_no_code(files):
            no_code.append(number)
        no_code_yaml_as_code += touches_no_code(files, yaml_is_code=True)

    print(f"{'first' if which == 0 else 'final'} patch set, {len(numbers)} changes, "
          f"{total_lines:,} lines\n")
    print("H1 generated or vendored files")
    for kind in GENERATED:
        share = gen_lines[kind] / total_lines
        print(f"  {kind:15} {gen_changes[kind]:4} changes  {gen_lines[kind]:9,} lines ({share:.1%})")
        for path in sorted(set(gen_examples.get(kind, [])))[:4]:
            print(f"      {path}")
    print(f"\nH3a test files: {test_changes} changes have at least one")
    for path in sorted(examples["test"])[::max(1, len(examples["test"]) // 8)][:8]:
        print(f"      {path}")
    print("  Not matched, but contain 'test', 'spec', 'unit' or 'functional':")
    for path, count in near_misses.most_common(12):
        print(f"      {count:4}  {path}")
    print(f"\nH3a touches no code: {len(no_code)} changes, left out of H3a")
    print(f"  Sensitivity, YAML counted as code: {no_code_yaml_as_code} changes")
    return no_code


if __name__ == "__main__":
    report(-1 if "--final" in sys.argv else 0)
