import re

_RE_UNDER_INSERT = re.compile(
    r"(?<![A-Za-zА-Яа-яЁё])под\s+(?:пластин[а-яё]*\s+)?([A-Za-zА-Яа-яЁё]{2,6})\s*(\d{2,6}(?:[A-Z]\d{2,4})*)?", re.I
)

text = "расточная державка под CCMT1204"
for m in _RE_UNDER_INSERT.finditer(text):
    print(f"Match: {m.group(0)}")
    print(f"  Group 1: {m.group(1)}")
    print(f"  Group 2: {m.group(2)}")

# Test with "пластину"
text2 = "расточная державка под пластину CCMT1204"
for m in _RE_UNDER_INSERT.finditer(text2):
    print(f"\nMatch: {m.group(0)}")
    print(f"  Group 1: {m.group(1)}")
    print(f"  Group 2: {m.group(2)}")