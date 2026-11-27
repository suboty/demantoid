from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def plot_convergence_behavior():
    generations = np.arange(201)
    t = generations / generations[-1]

    initial_fitness = 100
    final_fitness = 5
    delta = initial_fitness - final_fitness

    fast = final_fitness + delta * (
        (np.exp(-8 * t) - np.exp(-8))
        / (1 - np.exp(-8))
    )

    gradual = final_fitness + delta * (1 - t) ** 1.3

    delayed = np.where(
        t <= 0.6,
        100 - 25 * t,
        final_fitness + 80 * ((1 - t) / 0.4) ** 2,
    )

    fig, ax = plt.subplots(figsize=(12, 6))

    ax.plot(
        generations,
        fast,
        color='#059669',
        linewidth=3,
        label='Fast convergence',
    )

    ax.plot(
        generations,
        gradual,
        color='#6366F1',
        linewidth=3,
        label='Gradual convergence',
    )

    ax.plot(
        generations,
        delayed,
        color='#D97706',
        linewidth=3,
        label='Delayed improvement',
    )

    ax.scatter(
        generations[-1],
        final_fitness,
        color='#1E293B',
        s=65,
        zorder=5,
    )

    ax.annotate(
        'Same final fitness',
        xy=(generations[-1], final_fitness),
        xytext=(150, 50),
        fontsize=12,
        color='#1E293B',
        arrowprops={
            'arrowstyle': '->',
            'color': '#64748B',
            'linewidth': 1.2,
        },
    )

    ax.set(
        title='Same Result. Different Behavior.',
        xlabel='Generation',
        ylabel='Fitness',
        xlim=(0, 205),
        ylim=(0, 105),
    )

    ax.title.set_fontsize(22)
    ax.title.set_fontweight('bold')
    ax.title.set_position((0.5, 1.03))

    ax.xaxis.label.set_size(13)
    ax.yaxis.label.set_size(13)

    ax.set_xticks(np.arange(0, 201, 25))
    ax.set_yticks(np.arange(0, 101, 20))

    ax.tick_params(
        axis='both',
        labelsize=11,
        length=0,
        colors='#475569',
    )

    ax.grid(
        axis='y',
        linestyle='--',
        linewidth=0.8,
        alpha=0.2,
    )

    ax.set_axisbelow(True)

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.legend(
        loc='upper center',
        bbox_to_anchor=(0.5, -0.15),
        ncol=3,
        frameon=False,
        fontsize=12,
    )

    fig.tight_layout()

    fig.savefig(
        Path('assets', 'convergence_behavior.png'),
        dpi=300,
        bbox_inches='tight',
        transparent=True,
    )


if __name__ == '__main__':
    plot_convergence_behavior()
