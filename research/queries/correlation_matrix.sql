SELECT
    r.id AS run_id,
    (r.parameters ->> 'population_size')::integer AS population_size,
    (r.parameters ->> 'F')::double precision AS f,
    (r.parameters ->> 'CR')::double precision AS cr,
    MAX(m.pop_id) AS generations,
    EXTRACT(
        EPOCH FROM r.finished_at - r.started_at
    )::double precision AS duration,
    LAST(m.metric_value, m.pop_id) AS final_fitness
FROM demantoid_runs r
JOIN demantoid_metrics m
    ON m.run_id = r.id
WHERE m.metric_name = 'best_fitness'
    AND r.finished_at IS NOT null
    AND r.experiment_id = 1
GROUP BY
    r.id,
    r.parameters,
    r.started_at,
    r.finished_at
