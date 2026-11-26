from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import create_engine, text

engine = create_engine(
    "postgresql+psycopg2://demo_user:demo_password@localhost:16543/demantoid"
)

OUTPUT_DIR = Path('research', 'plots')
INPUT_DIR = Path('research', 'queries')
OUTPUT_DIR.mkdir(exist_ok=True)

COLORS = [
    "#059669",
    "#6366F1",
    "#F59E0B",
    "#0284C7",
    "#DB2777",
    "#64748B",
]

plt.rcParams.update({
    "figure.figsize": (12, 6),
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 16,
    "axes.titleweight": "bold",
    "axes.labelsize": 12,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.15,
    "legend.frameon": False,
    "lines.linewidth": 2,
    "axes.prop_cycle": plt.cycler(color=COLORS),
})


def query(sql, **params):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def read_query(name):
    with open(Path(INPUT_DIR, f'{name}.sql')) as f:
        data = f.read()
    print(data)
    return data


def save_figure(fig, name):
    fig.tight_layout()

    for extension in ("png", "svg"):
        fig.savefig(
            OUTPUT_DIR / f"{name}.{extension}",
            bbox_inches="tight",
        )

    plt.close(fig)


def plot_population_fitness():
    df = query(read_query('population_fitness'))

    fig, ax = plt.subplots()

    ax.fill_between(
        df["generation"],
        df["best"],
        df["worst"],
        color=COLORS[0],
        alpha=0.12,
        label="Population range",
    )

    ax.plot(
        df["generation"],
        df["best"],
        color="#065F46",
        label="Best fitness",
    )

    ax.plot(
        df["generation"],
        df["mean"],
        color="#10B981",
        label="Mean fitness",
    )

    ax.plot(
        df["generation"],
        df["worst"],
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

    save_figure(fig, "01_population_fitness")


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

    ax.set(
        title="Convergence Across Independent Runs",
        xlabel="Generation",
        ylabel="Best fitness",
    )

    ax.legend()

    save_figure(fig, "02_convergence")


if __name__ == '__main__':
    plot_population_fitness()
    plot_convergence()
