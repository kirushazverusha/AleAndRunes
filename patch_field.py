# -*- coding: utf-8 -*-
"""
Патч Ale & Runes:
  1) Поле 17x12 клеток по 85px (1445x1020) — заполняет зону между рукой и сайдбаром
  2) Чекпоинты «змейкой» как в GemTD: спавн слева сверху, таверна справа снизу
Запуск из корня проекта:  python patch_field.py
Резервные копии: *.bak рядом с файлами
"""
import os, re, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))

def read(path):
    with open(path, "rb") as f:
        data = f.read().decode("utf-8")
    return data.replace("\r\n", "\n"), ("\r\n" in data)

def write(path, text, crlf):
    if crlf:
        text = text.replace("\n", "\r\n")
    shutil.copy2(path, path + ".bak")
    with open(path, "wb") as f:
        f.write(text.encode("utf-8"))

def compiles(text, name):
    try:
        compile(text, name, "exec")
        return True
    except SyntaxError as e:
        print("   [ОШИБКА] %s не компилируется: %s" % (name, e))
        return False

def transform_grid(text, fname):
    stats = {"cols": 0, "rows": 0, "imports": 0}
    leftovers = []
    out = []
    for ln, line in enumerate(text.split("\n"), 1):
        if "GRID_SIZE" not in line:
            out.append(line); continue
        new = line
        if "import" in new or (new.strip().endswith(",") and
                               re.fullmatch(r"\s*[A-Za-z_0-9, ()]+", new)):
            t = new.replace("GRID_SIZE", "GRID_COLS, GRID_ROWS")
            if t != new:
                new = t; stats["imports"] += 1
        t = re.sub(r"\]\s*\*\s*GRID_SIZE\b", lambda m: m.group(0).replace("GRID_SIZE", "GRID_COLS"), new)
        if t != new: new = t; stats["cols"] += 1
        t = re.sub(r"GRID_SIZE\s*\*\s*CELL\b", "GRID_COLS * CELL", new)
        if t != new: new = t; stats["cols"] += 1
        t = re.sub(r"(for\s+(?:_|\bgy\b|ny|row|j|cy)\s+in\s+range\(\s*)GRID_SIZE\b", r"\1GRID_ROWS", new)
        if t != new: new = t; stats["rows"] += 1
        t = re.sub(r"(for\s+(?:gx|x|nx|col|i|cx)\s+in\s+range\(\s*)GRID_SIZE\b", r"\1GRID_COLS", new)
        if t != new: new = t; stats["cols"] += 1
        t = re.sub(r"\b(?:ny|gy|y|row|cy|celly|sy|wy)\s*[<>=!]=?\s*GRID_SIZE\b",
                   lambda m: m.group(0).replace("GRID_SIZE", "GRID_ROWS"), new)
        if t != new: new = t; stats["rows"] += 1
        t = re.sub(r"\b(?:nx|gx|x|col|cx|cellx|sx|wx)\s*[<>=!]=?\s*GRID_SIZE\b",
                   lambda m: m.group(0).replace("GRID_SIZE", "GRID_COLS"), new)
        if t != new: new = t; stats["cols"] += 1
        t = re.sub(r"\b(?:ny|gy|y|row|cy)\s*=\s*GRID_SIZE\b", lambda m: m.group(0).replace("GRID_SIZE", "GRID_ROWS"), new)
        if t != new: new = t; stats["rows"] += 1
        t = re.sub(r"\b(?:nx|gx|x|col|cx)\s*=\s*GRID_SIZE\b", lambda m: m.group(0).replace("GRID_SIZE", "GRID_COLS"), new)
        if t != new: new = t; stats["cols"] += 1
        if "GRID_SIZE" in new:
            leftovers.append((ln, line.strip()))
        out.append(new)
    return "\n".join(out), stats, leftovers

def transform_field_size(text, fname):
    stats = {"n": 0}
    leftovers = []
    out = []
    for ln, line in enumerate(text.split("\n"), 1):
        if "FIELD_SIZE" not in line:
            out.append(line); continue
        new = line
        if "import" in new or (new.strip().endswith(",") and
                               re.fullmatch(r"\s*[A-Za-z_0-9, ()]+", new)):
            t = new.replace("FIELD_SIZE", "FIELD_W, FIELD_H")
            if t != new: new = t; stats["n"] += 1
        for pat, repl in [
            (r"FIELD_X\s*\+\s*FIELD_SIZE\b", "FIELD_X + FIELD_W"),
            (r"FIELD_Y\s*\+\s*FIELD_SIZE\b", "FIELD_Y + FIELD_H"),
            (r"FIELD_SIZE\s*,\s*FIELD_SIZE", "FIELD_W, FIELD_H"),
        ]:
            t = re.sub(pat, repl, new)
            if t != new: new = t; stats["n"] += 1
        if "FIELD_SIZE" in new:
            leftovers.append((ln, line.strip()))
        out.append(new)
    return "\n".join(out), stats, leftovers

NEW_CHECKPOINTS = [
    (16, 1),
    (16, 6),
    (0, 6),
    (0, 10),
    (16, 10),
]

def replace_list(text, name, new_list_repr):
    m = re.search(r"(?m)^%s\s*=\s*\[" % name, text)
    if not m:
        return text, False
    i = m.end() - 1
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "[": depth += 1
        elif text[j] == "]":
            depth -= 1
            if depth == 0: break
    else:
        return text, False
    body = " [\n" + "\n".join("    (%d, %d)," % c for c in new_list_repr) + "\n]"
    return text[:m.start()] + name + " =" + body + text[j + 1:], True

def set_int(text, name, value):
    pat = r"(?m)^%s\s*=\s*(-?\d+)\s*(#.*)?$" % name
    if re.search(pat, text):
        return re.sub(pat, "%s = %d" % (name, value), text, count=1), True
    return text, False

def replace_line_block(text, pattern, replacement):
    if re.search(pattern, text, re.M):
        return re.sub(pattern, replacement, text, count=1, flags=re.M), True
    return text, False

def patch_config(path):
    print("=== game/config.py ===")
    text, crlf = read(path)
    ok = True
    def grab(name, default):
        m = re.search(r"(?m)^%s\s*=\s*(\d+)\b" % name, text)
        return int(m.group(1)) if m else default
    hand_w = grab("HAND_W", 140)
    sidebar_x = grab("SIDEBAR_X", None)
    if sidebar_x is None:
        sw = grab("SIDEBAR_W", None)
        sidebar_x = (grab("WIDTH", 1920) - sw) if sw else 1620
    hud_top = grab("HUD_TOP", 50)
    height = grab("HEIGHT", 1080)

    COLS, ROWS, CELL = 17, 12, 85
    fw, fh = COLS * CELL, ROWS * CELL
    fx = hand_w + (sidebar_x - hand_w - fw) // 2
    fy = hud_top + (height - hud_top - fh) // 2

    grid_block = (
        "# ---------- ПОЛЕ (прямоугольная сетка 17x12) ----------\n"
        "GRID_COLS = %d          # клеток по горизонтали\n"
        "GRID_ROWS = %d          # клеток по вертикали\n"
        "CELL = %d               # размер клетки, px\n"
        "FIELD_W = GRID_COLS * CELL   # ширина поля, %d px\n"
        "FIELD_H = GRID_ROWS * CELL   # высота поля, %d px"
    ) % (COLS, ROWS, CELL, fw, fh)

    text, r1 = replace_line_block(text, r"^GRID_SIZE\s*=\s*\d+.*$", grid_block)
    text, r2 = replace_line_block(text, r"^FIELD_SIZE\s*=.*$", "# (FIELD_SIZE больше не используется: FIELD_W/FIELD_H выше)")
    text, r3 = replace_line_block(text, r"^FIELD_X\s*=.*$", "FIELD_X = %d" % fx)
    text, r4 = replace_line_block(text, r"^FIELD_Y\s*=.*$", "FIELD_Y = %d" % fy)
    text, r5 = replace_list(text, "CHECKPOINTS", NEW_CHECKPOINTS)
    text, r6 = set_int(text, "SPAWN_X", 0)
    text, r7 = set_int(text, "SPAWN_Y", 0)
    text, r8 = set_int(text, "TAVERN_X", COLS - 1)
    text, r9 = set_int(text, "TAVERN_Y", ROWS - 1)

    print("   [OK] сетка: %dx%d, CELL=%d, поле %dx%d в точке (%d, %d)" % (COLS, ROWS, CELL, fw, fh, fx, fy))
    print("   [OK] CHECKPOINTS: " + ", ".join("(%d,%d)" % c for c in NEW_CHECKPOINTS))
    print("   [OK] SPAWN=(0,0), TAVERN=(%d,%d)" % (COLS - 1, ROWS - 1))
    labels = ["GRID_SIZE", "FIELD_SIZE", "FIELD_X", "FIELD_Y", "CHECKPOINTS", "SPAWN_X", "SPAWN_Y", "TAVERN_X", "TAVERN_Y"]
    res = [r1, r2, r3, r4, r5, r6, r7, r8, r9]
    missing = [l for l, r in zip(labels, res) if not r]
    if missing:
        print("   [ВНИМАНИЕ] не найдены строки для замены: %s" % ", ".join(missing))
        ok = False
    if not compiles(text, "config.py"): ok = False
    write(path, text, crlf)
    return ok

def main():
    files = [os.path.join(ROOT, "main.py")]
    for d in ("game", "ui"):
        dd = os.path.join(ROOT, d)
        if os.path.isdir(dd):
            files += [os.path.join(dd, f) for f in sorted(os.listdir(dd)) if f.endswith(".py")]
    cfg = os.path.join(ROOT, "game", "config.py")
    if not os.path.isfile(cfg):
        print("[СТОП] не найден game/config.py — запускай скрипт из корня проекта")
        sys.exit(1)

    all_ok = patch_config(cfg)
    leftovers_all = []
    for path in files:
        if path == cfg or not os.path.isfile(path):
            continue
        rel = os.path.relpath(path, ROOT)
        text, crlf = read(path)
        text, gstats, glo = transform_grid(text, rel)
        text, fstats, flo = transform_field_size(text, rel)
        changed = (gstats["cols"] or gstats["rows"] or gstats["imports"] or fstats["n"])
        if changed:
            print("=== %s ===" % rel)
            print("   [OK] GRID_SIZE: COLS=%d, ROWS=%d, импортов=%d; FIELD_SIZE=%d" %
                  (gstats["cols"], gstats["rows"], gstats["imports"], fstats["n"]))
        if not compiles(text, rel): all_ok = False
        if changed:
            write(path, text, crlf)
        leftovers_all += [(rel, l) for l in glo + flo]

    print()
    if leftovers_all:
        print("=== ПРОВЕРИТЬ ВРУЧНУЮ (неоднозначные GRID_SIZE/FIELD_SIZE) ===")
        for rel, (ln, s) in leftovers_all:
            print("  %s:%d: %s" % (rel, ln, s))
        print("  -> пришли эти строки в чат, я дам точечные правки")
    else:
        print("=== Неоднозначных мест не осталось ===")
    print()
    print("=== КОМПИЛЯЦИЯ: %s ===" % ("ВСЕ ФАЙЛЫ OK" if all_ok else "ЕСТЬ ОШИБКИ"))
    print()
    print("Готово. Теперь запусти:  python main.py")
    if all_ok:
        print('После проверки:  git add -A && git commit -m "Поле 17x12, чекпоинты как в GemTD" && git push')

main()
