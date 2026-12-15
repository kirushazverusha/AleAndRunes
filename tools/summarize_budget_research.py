"""Summarize paired Godot wave trials; Python standard library only."""
import argparse
import csv
import json
import math
import statistics as st
import random
from collections import defaultdict
from pathlib import Path


def pearson(xs, ys):
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    return st.correlation(xs, ys)


def wilson(k, n):
    z = 1.959963984540054
    p = k / n
    denominator = 1 + z*z/n
    middle = (p + z*z/(2*n)) / denominator
    radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / denominator
    return [100*(middle-radius), 100*(middle+radius)]


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row['wave'], row['multiplier'])].append(row)
    result = []
    for (wave, multiplier), trials in sorted(groups.items()):
        wins = sum(r['passed'] for r in trials)
        seed_groups = defaultdict(list)
        for r in trials:
            seed_groups[r['seed']].append(int(r['passed']))
        rates = [st.mean(v) for v in seed_groups.values()]
        rng = random.Random(20261215)
        bootstrap = sorted(100*st.mean(rng.choices(rates,k=len(rates))) for _ in range(1000))
        result.append(dict(
            wave=wave, multiplier=multiplier, n=len(trials), wins=wins,
            pass_pct=100*wins/len(trials), wilson95=wilson(wins,len(trials)),
            seed_cluster_bootstrap95=[bootstrap[24],bootstrap[974]],
            strategies={s:dict(n=sum(r['strategy']==s for r in trials),
                pass_pct=100*st.mean(int(r['passed']) for r in trials if r['strategy']==s),
                wilson95=wilson(sum(int(r['passed']) for r in trials if r['strategy']==s),sum(r['strategy']==s for r in trials)))
                for s in sorted({r['strategy'] for r in trials})},
            no_leaks_pct=100*sum(r['no_leaks'] for r in trials)/len(trials),
            mean_cost=st.mean(r['cost'] for r in trials),
            mean_hp=st.mean(r['queue_hp'] for r in trials),
            mean_nominal_dps=st.mean(r['nominal_dps'] for r in trials),
            max_peak_dps=max(r['peak_dps'] for r in trials),
            mean_peak_dps=st.mean(r['peak_dps'] for r in trials),
            mean_average_dps=st.mean(r['average_dps'] for r in trials),
            timeouts=sum(r['timeout'] for r in trials)))
    # Within-wave correlations avoid confounding by the automatic HP growth.
    correlations = []
    for wave in sorted({r['wave'] for r in rows}):
        sample = [r for r in rows if r['wave'] == wave]
        correlations.append(dict(wave=wave,
            cost_pass_r=pearson([r['cost'] for r in sample], [int(r['passed']) for r in sample]),
            nominal_pass_r=pearson([r['nominal_dps'] for r in sample], [int(r['passed']) for r in sample]),
            peak_pass_r=pearson([r['peak_dps'] for r in sample], [int(r['passed']) for r in sample]),
            nominal_hp_ratio_pass_r=pearson([r['nominal_dps']/max(1,r['queue_hp']) for r in sample], [int(r['passed']) for r in sample])))
    return result, correlations


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('--output', type=Path, default=Path('docs/research/budget-summary.json'))
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding='utf-8-sig'))
    rows = data['rows']
    summary, correlations = summarize(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(summary=summary, correlations=correlations), ensure_ascii=False, indent=2), encoding='utf-8')
    with args.output.with_suffix('.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    lines = ['# Результаты боевых испытаний', '',
        f'Условное прохождение отдельной волны со 100 HP; равный вес {len(set(r["strategy"] for r in rows))} стратегий. '
        'Множитель 1,00 — текущий состав. Поздние множители изменяют число обычных врагов, сохраняя боссов.', '',
        '| Волна | 50% нагрузки | 75% | 100% | 125% | 150% | Макс. измеренный DPS за 1 с, 100% | Средний номинальный DPS | HP очереди, 100% |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for wave in sorted({r['wave'] for r in summary}):
        cells = {r['multiplier']:r for r in summary if r['wave']==wave}
        if 1.0 not in cells:
            continue
        base = cells[1.0]
        percentages = [f'{cells[m]["pass_pct"]:.0f}%' if m in cells else '—' for m in [.5,.75,1,1.25,1.5]]
        lines.append('| '+ ' | '.join([str(wave)]+percentages+[
            f'{base["max_peak_dps"]:.1f}',f'{base["mean_nominal_dps"]:.1f}',f'{base["mean_hp"]:.0f}'])+' |')
    lines += ['', 'Это лучший наблюдавшийся секундный урон в выборке, а не доказанный максимум. '
        'Подробности по стратегиям, числу испытаний, прорывам, корреляциям и интервалам находятся в JSON/CSV.', '']
    args.output.with_name('budget-tables.md').write_text('\n'.join(lines),encoding='utf-8')
    print(f'{len(rows)} trials, {len(summary)} wave/budget cells; {sum(r["timeout"] for r in rows)} timeouts')
    for wave in sorted({r['wave'] for r in rows}):
        cells = [r for r in summary if r['wave']==wave]
        print(wave, ' '.join(f'{r["multiplier"]:.2f}={r["pass_pct"]:.1f}%' for r in cells))


if __name__ == '__main__':
    main()
