"""Readable 1-25 wave availability, tower counts and measured win percentages."""
import json
from pathlib import Path
import statistics as st
from check_port import constant


def main():
    root=Path('docs/research')
    plans=json.loads((root/'available-towers.json').read_text(encoding='utf-8'))
    avail=json.loads((root/'recipe-availability.json').read_text(encoding='utf-8'))
    recipes=constant('RECIPES')
    grades=['','I','II','III','IV','V']
    def label(key):
        parts=key.split(':')
        return recipes[parts[1]]['name'] if parts[0]=='recipe' else parts[1]+' '+grades[int(parts[2])]
    def composition(counts):return ', '.join(f'{label(k)} ×{n}' for k,n in counts.items())
    combat_path=root/'optimized-results-all.json'
    combat=json.loads(combat_path.read_text(encoding='utf-8'))['rows'] if combat_path.exists() else []
    def percent(w,m,strategy=None):
        sample=[r for r in combat if r['wave']==w and r['multiplier']==m and (strategy is None or r['strategy']==strategy)]
        return f'{100*st.mean(r["passed"] for r in sample):.0f}%' if sample else '—'
    table=['# Доступная сила защиты: волны 1–25','','Пять фактических раздач Godot; одна установка за волну. Рагнарёк разрешён в исследовательском сценарии с волны 24. Максимум ниже — лучший найденный ресурсный план ограниченного поиска, а не доказанный глобальный максимум. Доход от улучшений и даров отсутствует.','',
        '| Волна | DPS по одной цели, диапазон лучших планов | Башен в этих планах | Лучший DPS по 3 целям | Победы 50% нагрузки | 75% | 100% | 125% | 150% |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    counts=['# Составы сильнейших найденных защит','','Для каждой волны выбран лучший по прямому номинальному DPS вариант среди пяти seed. Составы разных волн могут происходить из разных прошлых решений; это не маршрут одной непрерывной партии.','','| Волна | Seed | DPS | Башен | Состав |','|---|---:|---:|---:|---|']
    split=['# Прохождение по типу оптимизации','','По пять независимых seed на каждую стратегию/нагрузку. Проценты условны для снимков защиты и 100 HP; шаг 20 процентных пунктов на стратегию.','','| Волна | Прямой DPS: 50% / 75% / 100% / 125% / 150% | Урон по группе: 50% / 75% / 100% / 125% / 150% |','|---|---|---|']
    for w in range(1,26):
        sample=[r for r in plans['rows'] if r['wave']==w]
        best=max(sample,key=lambda r:r['max_primary_dps'])
        dps=[r['max_primary_dps'] for r in sample]
        n=[len(r['primary_inventory']) for r in sample]
        table.append('| '+' | '.join([str(w),f'{min(dps):.1f}–{max(dps):.1f}',f'{min(n)}–{max(n)}',f'{max(r["crowd3_dps"] for r in sample):.1f}']+[percent(w,m) for m in [.5,.75,1,1.25,1.5]])+' |')
        counts.append(f'| {w} | {best["seed"]} | {best["max_primary_dps"]:.1f} | {len(best["primary_inventory"])} | {composition(best["primary_counts"])} |')
        split.append('| '+str(w)+' | '+' | '.join(' / '.join(percent(w,m,s) for m in [.5,.75,1,1.25,1.5]) for s in ['optimized_primary','optimized_crowd3'])+' |')
    table += ['', 'Проценты объединяют две исследовательские стратегии с равным весом (10 боёв на ячейку, пять seed). Максимизация DPS по группе использует три цели, ожидаемые криты, цепи и два соседа взрыва; яд, ауры поддержки и дальность не входят в её целевую функцию. Реальный бой Godot учитывает все действующие игровые эффекты.', '', '[Составы по волнам](tower-compositions.md) · [Количество доступных рецептов](recipe-availability-table.md) · [Проценты отдельно по стратегиям](optimized-strategies.md)', '']
    matrix=['# Доступность рецептов и количество','','Ресурсный максимум для каждого рецепта рассчитывается отдельно по фактическим рукам; значения разных строк нельзя складывать. Таблица показывает наибольшее найденное число среди пяти seed. Промежуточный лимит хранения компонентов и геометрия ослаблены; это ресурсная доступность, не гарантированный боевой маршрут.','','| Рецепт | Первая волна среди пяти раздач, сценарий | Количество к 5-й | к 10-й | к 15-й | к 20-й | к 25-й |','|---|---:|---:|---:|---:|---:|---:|']
    for key,recipe in recipes.items():
        def qty(r):return 0 if key=='ragnarok' and r['wave']<24 else r['recipe_max_counts'][key]
        first=min((r['wave'] for r in avail['rows'] if qty(r)>0),default=None)
        matrix.append('| '+' | '.join([recipe['name'],str(first or '—')]+[str(max(qty(r) for r in avail['rows'] if r['wave']==w)) for w in [5,10,15,20,25]])+' |')
    matrix += ['', 'Скади открывается перед 7-й волной после прохождения 6-й. Рагнарёк ограничен волной 24 по условию исследования; в текущей игре такого запрета нет. Доступность обычных рун по типам и уровням для каждой волны хранится в `recipe-availability.json`, поле `rune_max_counts`.', '']
    for name,lines in [('available-towers-table.md',table),('tower-compositions.md',counts),('recipe-availability-table.md',matrix),('optimized-strategies.md',split)]:
        (root/name).write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Wrote 25-wave availability tables; combat rows:',len(combat))


if __name__=='__main__':main()
