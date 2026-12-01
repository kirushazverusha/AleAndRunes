# gen_sounds.py — генератор звуков и музыки игры (запусти один раз: python gen_sounds.py)
import math, wave, struct, os, random

SR = 44100  # частота дискретизации для эффектов

def clamp(s):
    return max(-32767, min(32767, s))

def mix(*layers):
    """Складывает звуковые слои (короткие дополняются нулями до длины самого длинного)."""
    n = max(len(l) for l in layers)
    out = [0.0] * n
    for l in layers:
        for i, s in enumerate(l):
            out[i] += s
    return out

def normalize(samples, target=0.85):
    """Нормализует громкость так, чтобы пик был target от максимума (без клиппинга)."""
    peak = max(abs(s) for s in samples) or 1.0
    k = target * 32767 / peak
    return [clamp(int(s * k)) for s in samples]

def tone(f_start, f_end, dur_ms, vol=1.0, attack_ms=5, harmonics=(1.0,), curve=1.0):
    """Тон: синус с обертонами, свип частоты f_start->f_end, огибающая атака+затухание."""
    n = int(SR * dur_ms / 1000)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / n
        f = f_start + (f_end - f_start) * (t ** curve)
        phase += 2 * math.pi * f / SR
        a = max(1, int(SR * attack_ms / 1000))
        e = i / a if i < a else math.exp(-4.5 * (i - a) / n)
        s = sum(h * math.sin(phase * (j + 1)) for j, h in enumerate(harmonics))
        out.append(vol * e * s)
    return out

def noise(dur_ms, vol=1.0, attack_ms=2, lp=0.4):
    """Шум с атакой и быстрым затуханием; lp — сглаживание (меньше = глуше)."""
    n = int(SR * dur_ms / 1000)
    out = []
    prev = 0.0
    for i in range(n):
        prev = prev + lp * (random.uniform(-1, 1) - prev)
        a = max(1, int(SR * attack_ms / 1000))
        e = i / a if i < a else math.exp(-9.0 * (i - a) / n)
        out.append(vol * e * prev)
    return out

def silence(dur_ms):
    return [0.0] * int(SR * dur_ms / 1000)

def concat(*parts):
    out = []
    for p in parts:
        out.extend(p)
    return out

def note(f, d):
    """Нота с обертонами — для мелодий победы/поражения."""
    return tone(f, f, d, vol=1.0, attack_ms=4, harmonics=(1.0, 0.45, 0.2, 0.1))

def write_wav(path, samples, rate=SR):
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(b"".join(struct.pack("<h", clamp(int(s))) for s in samples))

random.seed(42)

# ============================================================
#  ЭФФЕКТЫ
# ============================================================
SOUNDS = {}

# ВЫСТРЕЛ: свип вниз с обертонами + шумовой щелчок
SOUNDS["shot"] = normalize(
    mix(tone(950, 320, 140, vol=0.8, harmonics=(1.0, 0.35, 0.12)),
        noise(30, vol=0.5)),
    target=0.55)

# КЛИК: двухчастотный тик
SOUNDS["click"] = normalize(
    mix(tone(1650, 1650, 35, vol=0.9, attack_ms=1),
        tone(820, 820, 55, vol=0.6, attack_ms=1)),
    target=0.5)

# СМЕРТЬ ВРАГА: рык с обертонами + шипение
SOUNDS["death"] = normalize(
    mix(tone(280, 65, 260, vol=1.0, harmonics=(1.0, 0.5, 0.3, 0.15), curve=0.7),
        noise(120, vol=0.35, lp=0.2)),
    target=0.6)

# УДАР ПО ТАВЕРНЕ: глухой бас с шумовым панчем
SOUNDS["tavern_hit"] = normalize(
    mix(tone(110, 55, 300, vol=1.0, harmonics=(1.0, 0.6, 0.25), curve=0.8),
        noise(60, vol=0.8, lp=0.6)),
    target=0.8)

# МОНЕТКА: два восходящих звона (награда за волну)
coin_a = tone(1050, 1050, 90, vol=1.0, attack_ms=1, harmonics=(1.0, 0.4))
coin_b = tone(1400, 1400, 160, vol=1.0, attack_ms=1, harmonics=(1.0, 0.4))
SOUNDS["coin"] = normalize(mix(coin_a, concat(silence(70), coin_b)), target=0.5)

# ПОБЕДА: мажорное арпеджио C5-E5-G5-C6
SOUNDS["win"] = normalize(
    concat(note(523, 400), silence(120),
           note(659, 400), silence(120),
           note(784, 400), silence(120),
           tone(1047, 1047, 600, vol=1.0, harmonics=(1.0, 0.45, 0.2, 0.1))),
    target=0.7)

# ПОРАЖЕНИЕ: минорное нисходящее на фоне дрона
drone = tone(82, 82, 1500, vol=0.5, harmonics=(1.0, 0.5, 0.3))
SOUNDS["lose"] = normalize(
    mix(concat(note(330, 350), silence(150),
               note(294, 350), silence(150),
               note(247, 500), silence(200),
               note(220, 700)),
        drone),
    target=0.7)

os.makedirs(os.path.join("assets", "sounds"), exist_ok=True)
for name, samples in SOUNDS.items():
    write_wav(os.path.join("assets", "sounds", f"{name}.wav"), samples)
    print(f"OK: assets/sounds/{name}.wav ({len(samples) / SR:.2f} с)")

# ============================================================
#  МУЗЫКА МЕНЮ
# ============================================================
SR_M = 22050  # для музыки хватит меньшей частоты — файл легче

def add_tone(buf, start_s, freq, dur_s, vol, harmonics=(1.0,), attack_s=0.01):
    """Добавляет затухающий тон в буфер, начиная с позиции start_s (сек)."""
    n = int(SR_M * dur_s)
    start = int(start_s * SR_M)
    phase = 0.0
    a = max(1, int(SR_M * attack_s))
    for i in range(n):
        idx = start + i
        if idx >= len(buf):
            break
        t = i / n
        phase += 2 * math.pi * freq / SR_M
        env = (i / a if i < a else 1.0) * (1.0 - t) ** 1.5
        s = sum(h * math.sin(phase * (j + 1)) for j, h in enumerate(harmonics))
        buf[idx] += vol * env * s

def gen_menu_music():
    """Спокойный тавернный луп: бас + арпеджио + мелодия, Am -> F -> C -> G."""
    bpm = 90
    beat = 60.0 / bpm                       # 0.667 с на долю
    bar = 4 * beat                          # такт
    total = int(SR_M * (4 * bar + 0.5))     # 4 такта + хвост перед лупом
    music = [0.0] * total

    chords = [
        (220.00, 261.63, 329.63),   # Am
        (174.61, 220.00, 261.63),   # F
        (261.63, 329.63, 392.00),   # C
        (196.00, 246.94, 293.66),   # G
    ]
    bass_notes = [110.00, 87.31, 130.81, 98.00]

    for i, chord in enumerate(chords):
        t0 = i * bar
        # бас — тянется весь такт
        add_tone(music, t0, bass_notes[i], bar * 0.95, 0.30,
                 harmonics=(1.0, 0.4), attack_s=0.05)
        # арпеджио восьмыми нотами — «перебор»
        step = bar / 8
        for k in range(8):
            f = chord[k % 3]
            add_tone(music, t0 + k * step, f, step * 1.3, 0.10)

    # мелодия: (частота, длительность в долях)
    melody = [
        (440.00, 1), (523.25, 1), (659.26, 1), (523.25, 1),
        (440.00, 1.5), (392.00, 0.5), (349.23, 2),
        (329.63, 1), (392.00, 1), (523.25, 1), (392.00, 1),
        (493.88, 1.5), (440.00, 0.5), (392.00, 1), (293.66, 1),
    ]
    pos = 0.0
    for f, b in melody:
        add_tone(music, pos * beat, f, b * beat * 1.15, 0.22,
                 harmonics=(1.0, 0.35, 0.12), attack_s=0.02)
        pos += b

    peak = max(abs(s) for s in music) or 1.0
    k = 0.55 * 32767 / peak
    data = [clamp(int(s * k)) for s in music]
    os.makedirs(os.path.join("assets", "music"), exist_ok=True)
    write_wav(os.path.join("assets", "music", "menu_theme.wav"), data, rate=SR_M)
    print(f"OK: assets/music/menu_theme.wav ({total / SR_M:.1f} с)")

gen_menu_music()
print("Готово!")
