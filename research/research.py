import json
import os
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from sqlalchemy import create_engine, text

OUTPUT_DIR = Path('research', 'plots')
INPUT_DIR = Path('research', 'queries')
COLORS = [
    "#059669",
    "#6366F1",
    "#F59E0B",
    "#0284C7",
    "#DB2777",
    "#64748B",
]


def query(sql, **params):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)

def read_query(name):
    with open(Path(INPUT_DIR, f'{name}.sql')) as f:
        data = f.read()
    return data


def save_figure(fig, name):
    fig.tight_layout()
    fig.savefig(
        OUTPUT_DIR / f"{name}.png",
        bbox_inches="tight",
    )
    plt.close(fig)


def plot_population_fitness():
    df = query(read_query('population_fitness'))
    fig, ax = plt.subplots()

    generation = df["generation"].to_numpy(dtype=np.float64)
    best = df["best"].to_numpy(dtype=np.float64)
    mean = df["mean"].to_numpy(dtype=np.float64)
    worst = df["worst"].to_numpy(dtype=np.float64)

    fig, ax = plt.subplots()

    ax.fill_between(
        generation,
        best,
        worst,
        color=COLORS[0],
        alpha=0.12,
        label="Population range",
    )

    ax.plot(
        generation,
        best,
        color="#065F46",
        label="Best fitness",
    )

    ax.plot(
        generation,
        mean,
        color="#10B981",
        label="Mean fitness",
    )

    ax.plot(
        generation,
        worst,
        color="#94A3B8",
        linestyle="--",
        label="Worst fitness",
    )

    ax.set(
        title="Population Fitness Dynamics",
        xlabel="Generation",
        ylabel="Fitness",
    )

    ax.legend()

    save_figure(fig, "population_fitness")


def plot_convergence():
    df = query(read_query('convergence'))
    fig, ax = plt.subplots()
    groups = df.groupby(["experiment", "population_size"])

    for i, ((experiment, np_size), group) in enumerate(groups):
        color = COLORS[i % len(COLORS)]
        ax.plot(
            group["generation"],
            group["median"],
            color=color,
            label=f"{experiment}, NP={np_size}",
        )
        ax.fill_between(
            group["generation"],
            group["q1"],
            group["q3"],
            color=color,
            alpha=0.15,
        )
    ax.set_title(
        "Convergence Across Independent Runs",
        fontsize=22,
        fontweight="bold",
    )
    ax.set_xlim(0, 200)
    ax.set_xticks(np.arange(0, 201, 25))
    ax.set_xlabel("Generation", fontsize=16)
    ax.set_ylabel("Best fitness", fontsize=16)
    ax.tick_params(axis="both", labelsize=14)
    ax.legend(fontsize=20)
    fig.set_size_inches(18.5, 6.5)
    save_figure(fig, "convergence")


def plot_rolling_statistics():
    df = query(read_query('rolling_stats'))

    fig, ax = plt.subplots()

    ax.plot(
        df["bucket"],
        df["fitness"],
        color="#94A3B8",
        linewidth=1,
        alpha=0.7,
        label="Raw observations",
    )

    ax.plot(
        df["bucket"],
        df["rolling_mean"],
        color=COLORS[0],
        label="Rolling mean",
    )

    ax.fill_between(
        df["bucket"],
        df["rolling_mean"] - df["rolling_std"],
        df["rolling_mean"] + df["rolling_std"],
        color=COLORS[0],
        alpha=0.15,
        label="standard deviation",
    )

    ax.set(
        title="Rolling Fitness Statistics",
        xlabel="Time (UTC)",
        ylabel="Fitness",
    )

    ax.legend()
    save_figure(fig, "rolling_statistics")


def plot_correlation_matrix():
    df = query(read_query('correlation_matrix'))

    df = df.drop(columns="run_id")

    df = df.loc[:, df.nunique() > 1]

    correlation = df.corr(
        method="spearman",
        min_periods=3,
    )

    fig, ax = plt.subplots(figsize=(9, 8))

    image = ax.imshow(
        correlation,
        cmap="PRGn",
        vmin=-1,
        vmax=1,
    )

    labels = [
        name.replace("_", " ").title()
        for name in correlation.columns
    ]

    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))

    ax.set_xticklabels(
        labels,
        rotation=35,
        ha="right",
    )

    ax.set_yticklabels(labels)

    for i in range(len(labels)):
        for j in range(len(labels)):
            value = correlation.iloc[i, j]

            ax.text(
                j,
                i,
                f"{value:.2f}",
                ha="center",
                va="center",
                color="white" if abs(value) > 0.6 else "black",
            )

    fig.colorbar(
        image,
        ax=ax,
        label="Spearman correlation",
    )

    ax.set_title("Experimental Parameter Correlations")
    ax.grid(False)

    save_figure(fig, "correlation_matrix")


def plot_fitness_spread():
    df = query(read_query('fitness_spread'))

    fig, ax = plt.subplots()

    ax.plot(
        df["generation"],
        df["spread"],
        color=COLORS[0],
    )

    ax.fill_between(
        df["generation"],
        0,
        df["spread"],
        color=COLORS[0],
        alpha=0.15,
    )

    ax.set(
        title="Population Fitness Spread",
        xlabel="Generation",
        ylabel="Worst fitness - Best fitness",
    )

    save_figure(fig, "fitness_spread")


if __name__ == '__main__':
    os.makedirs(Path('research', 'cache'), exist_ok = True)
    os.makedirs(Path('research', 'plots'), exist_ok = True)

    engine = create_engine(
        "postgresql+psycopg2://demo_user:demo_password@localhost:16543/demantoid"
    )

    # get data for language analysis
    repos = []
    stat_bytes_result = {}
    stat_counts_result = {}
    stat_bytes_result_file = 'stat_bytes_result.json'
    stat_counts_result_file = 'stat_counts_result.json'

    if (
        os.path.isfile(Path('research', 'cache', stat_bytes_result_file))
        and os.path.isfile(Path('research', 'cache', stat_counts_result_file))
    ):
        with open(Path('research', 'cache', stat_bytes_result_file), 'r') as f:
            stat_bytes_result = json.load(f)

        with open(Path('research', 'cache', stat_counts_result_file), 'r') as f:
            stat_counts_result = json.load(f)
    else:
        with open(Path('research', 'evolutionary_algorithms_repos.md'), 'r') as f:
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

    # prepare plots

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
    fig.savefig(Path('research', 'plots', 'languages.png'), dpi=300, bbox_inches='tight')

    plot_population_fitness()
    plot_convergence()
    plot_rolling_statistics()
    plot_correlation_matrix()
    plot_fitness_spread()
