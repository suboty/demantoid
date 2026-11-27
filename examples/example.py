import numpy as np
from thefittest.optimizers import SHADE

from demantoid import (
    DemantoidMetric,
    DemantoidWriteMode,
    add_metrics,
    create_experiment,
    create_run,
    demantoid_close,
    demantoid_connect,
    finish_run,
    set_batch_size,
    set_write_mode,
)


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def optimize(conn, population):
    step = 0
    best = float('inf')
    check(
        create_run(
            conn,
            f'algorithm=SHADE population_size={population} '
            f'dimension=10 iterations=200 seed=42'
        ),
        'create_run failed'
    )

    def rastrigin(x):
        nonlocal step, best
        values = np.sum(x**2 - 10 * np.cos(2 * np.pi * x) + 10, axis=1)
        step += 1
        best = min(best, float(values.min()))

        metrics = (DemantoidMetric * 3)(
            DemantoidMetric(step, b'best_fitness', float(values.min())),
            DemantoidMetric(step, b'mean_fitness', float(values.mean())),
            DemantoidMetric(step, b'worst_fitness', float(values.max())),
        )
        check(add_metrics(conn, metrics, len(metrics)), 'add_metrics failed')
        return values

    optimizer = SHADE(
        fitness_function=rastrigin, iters=200, pop_size=population,
        left_border=-5.12, right_border=5.12, num_variables=10,
        minimization=True, random_state=42, n_jobs=1,
    )
    optimizer.fit()
    check(finish_run(conn), 'finish_run failed')
    print(f'Population {population}: {best}')


def main():

    connection_str = "host=localhost \
    port=16543 \
    dbname=demantoid \
    connect_timeout=10 \
    user=demo_user \
    password=demo_password"

    conn = demantoid_connect(connection_str)
    check(
        bool(conn),
        'Connection failed'
    )
    try:
        check(
            create_experiment(conn, 'tablename=python_shade_rastrigin'),
            'create_experiment failed'
        )
        check(
            set_write_mode(conn, DemantoidWriteMode.COPY_BINARY),
            'set_write_mode failed'
        )
        check(
            set_batch_size(conn, 100),
            'set_batch_size failed'
        )
        for population in (250, 500, 1000):
            optimize(conn, population)
    finally:
        demantoid_close(conn)


if __name__ == '__main__':
    main()
