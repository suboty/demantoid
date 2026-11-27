from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties

if __name__ == '__main__':
    np.random.seed(65342)

    scale = 50
    array = np.random.randint(5, size=(3, 6))
    array = np.kron(
        array,
        np.ones((scale, scale), dtype=array.dtype),
    )

    fig, ax = plt.subplots(figsize=(12, 3))

    ax.imshow(
        array,
        cmap='YlGn',
        interpolation='nearest',
        extent=(0, 6, 0, 3),
    )

    font = FontProperties(
        fname=Path('assets', 'IBM_Plex_Sans', 'IBMPlexSans-Medium.ttf'),
        size=64,
    )

    ax.text(
        6.7,
        1.5,
        'Demantoid',
        fontproperties=font,
        color='#004529',
        ha='left',
        va='center',
    )

    ax.set_xlim(0, 23)
    ax.set_ylim(0, 3)
    ax.set_aspect('equal')
    ax.axis('off')

    Path('assets').mkdir(parents=True, exist_ok=True)

    fig.savefig(
        Path('assets', 'logo.png'),
        dpi=300,
        bbox_inches='tight',
        pad_inches=0.1,
        transparent=True,
    )

    plt.close(fig)
