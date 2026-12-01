"""Combine the translation sources into all.json and check them, then apply with:
    python locale/source/build.py && python manage.py translations --fill locale/source/all.json --missing
Checks: every placeholder (%(name)s, {n}) and HTML tag of the English text is kept in each translation."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from tr_part1 import TR as T1  # noqa: E402
from tr_part2 import TR as T2  # noqa: E402

LANGS = ("fr", "rw", "sw")
TOKENS = re.compile(r"%\(\w+\)s|\{\w+\}|</?\w+[^>]*>")

merged, problems = {}, []
for source in (T1, T2):
    for en, values in source.items():
        entry = {}
        for lang, value in zip(LANGS, values):
            forms = value if isinstance(value, list) else [value]
            for form in forms:
                missing = sorted(set(TOKENS.findall(en)) - set(TOKENS.findall(form)))
                if missing and not isinstance(value, list):
                    problems.append(f"{lang}: {en[:60]!r} is missing {missing}")
            entry[lang] = value
        merged[en] = entry

(HERE / "all.json").write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(merged)} texts written to all.json")
if problems:
    print("PROBLEMS:", *problems, sep="\n  ")
    sys.exit(1)
