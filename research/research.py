import json
import os
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import requests

if __name__ == '__main__':
    os.makedirs('cache', exist_ok = True)
    os.makedirs('plots', exist_ok = True)

    # get data
    repos = []
    stat_bytes_result = {}
    stat_counts_result = {}
    stat_bytes_result_file = 'stat_bytes_result.json'
    stat_counts_result_file = 'stat_counts_result.json'

    if (
        os.path.isfile(Path('cache', stat_bytes_result_file))
        and os.path.isfile(Path('cache', stat_counts_result_file))
    ):
        with open(Path('cache', stat_bytes_result_file), 'r') as f:
            stat_bytes_result = json.load(f)

        with open(Path('cache', stat_counts_result_file), 'r') as f:
            stat_counts_result = json.load(f)
    else:
        with open('evolutionary_algorithms_repos.md', 'r') as f:
            for line in f.readlines()[2:]:
                line = line.replace('\n', '')
                try:
                    repos.append(
                        re.search(
                            pattern=r'(?<=\]\()[^\)]*',
                            string=line.split(' | ')[3]
                        ).group(0)
                    )
                except AttributeError:
                    print(f'Error while repo link parsing: line <{line}>')

        total_bytes_counter = Counter()
        total_counts_counter = Counter()

        with requests.Session() as session:
            for repo in repos:
                path = urlparse(repo).path.strip('/').split('/')
                owner, name = path[:2]
                url = f'https://api.github.com/repos/{owner}/{name}/languages'
                response = session.get(url, timeout=20)
                response.raise_for_status()
                response = response.json()
                total_bytes_counter.update(response)
                total_counts_counter.update(response.keys())
                time.sleep(0.5)

        total_bytes = sum(total_bytes_counter.values())
        total_counts = sum(total_counts_counter.values())

        for language, size in total_bytes_counter.most_common():
            percentage = 100 * size / total_bytes
            stat_bytes_result[language] = round(percentage, 2)

        for language, count in total_counts_counter.most_common():
            percentage = 100 * count / total_counts
            stat_counts_result[language] = round(percentage, 2)

        with open(Path('cache', stat_bytes_result_file), 'w') as f:
            json.dump(stat_bytes_result, f, indent=4)

        with open(Path('cache', stat_counts_result_file), 'w') as f:
            json.dump(stat_counts_result, f, indent=4)

    # prepare plot

    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    limit = 9

    datasets = [
        ('Share of \nSource Code', stat_bytes_result),
        ('Share of \nLang Occurrences', stat_counts_result),
    ]

    languages = list(dict.fromkeys(
        lang for _, data in datasets for lang in list(data)[:limit]
    ))
    palette = plt.get_cmap('tab20').colors[::2] + plt.get_cmap('tab20').colors[1::2]
    colors = {lang: palette[i % len(palette)] for i, lang in enumerate(languages)}
    colors['Other'] = '#BDBDBD'

    for ax, (title, data) in zip(axes, datasets):
        values = dict(list(data.items())[:limit])
        values['Other'] = max(0, 100 - sum(values.values()))

        wedges, _ = ax.pie(
            values.values(),
            colors=[colors[lang] for lang in values],
            startangle=90,
            counterclock=False,
            wedgeprops={'width': 0.35, 'edgecolor': 'white', 'linewidth': 2},
        )

        ax.text(
            0, 0, title,
            ha='center', va='center',
            fontsize=10, fontweight='bold'
        )

        ax.legend(
            wedges,
            [f'{lang}  {value:.1f}%' for lang, value in values.items()],
            loc='center left',
            bbox_to_anchor=(1.0, 0.5),
            frameon=False,
            fontsize=10,
            labelspacing=1.2,
        )

    plt.subplots_adjust(wspace=1.0)
    fig.savefig(Path('plots', 'results.png'), dpi=300, bbox_inches='tight')
