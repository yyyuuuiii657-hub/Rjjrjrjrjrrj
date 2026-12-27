#!/usr/bin/env python3
"""Добавляет случайный разброс к интервалу повтора и длительности удержания."""
import re, sys, pathlib

root = pathlib.Path(sys.argv[1])
spread = int(sys.argv[2]) if len(sys.argv) > 2 else 10
if spread < 0:
    sys.exit("Разброс не может быть отрицательным")

KEY = re.compile(r"(?i)repeat_?rate|hold_?down")
VAR = re.compile(r"\bva[lr]\s+(\w+)[^=\n]*=([^\n]*(?:\n\s*[?.][^\n]*)*)")
CALL = re.compile(r"(?<![\w.])delay\(")

def closing(text, i):
    depth = 1
    while depth and i < len(text):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        i += 1
    return i - 1

total, seen = 0, []
files = [p for p in root.rglob("*.kt") if "src/main/" in p.as_posix()]
for path in files:
    text = path.read_text(encoding="utf-8")
    names = {m[1] for m in VAR.finditer(text) if KEY.search(m[2])}
    out, pos = [], 0
    for m in CALL.finditer(text):
        end = closing(text, m.end())
        arg = re.sub(r"^\s*timeMillis\s*=", "", text[m.end():end]).strip().rstrip(",")
        line = text.count("\n", 0, m.start()) + 1
        seen.append(f"{path.relative_to(root)}:{line}: delay({arg})")
        if not (KEY.search(arg) or arg in names):
            continue
        new = (f"delay(({arg}).toLong().let {{ kotlin.random.Random.nextLong("
               f"maxOf(it - {spread}L, 1L), maxOf(it + {spread}L, 1L) + 1L) }})")
        out += [text[pos:m.start()], new]
        pos = end + 1
        total += 1
        print("Изменено:", seen[-1])
    if out:
        path.write_text("".join(out) + text[pos:], encoding="utf-8")

if not total:
    print("\n".join(seen))
    sys.exit("Не найдено ни одного места для патча. Пришлите этот лог.")
print(f"Готово: {total} мест, разброс ±{spread} мс")
