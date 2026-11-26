SELECT
    e.name AS experiment,
    (r.parameters ->> 'population_size')::integer AS population_size,
    m.pop_id AS generation,
    PERCENTILE_CONT(0.25)
        WITHIN GROUP (ORDER BY m.metric_value) AS q1,
    PERCENTILE_CONT(0.50)
        WITHIN GROUP (ORDER BY m.metric_value) AS median,
    PERCENTILE_CONT(0.75)
        WITHIN GROUP (ORDER BY m.metric_value) AS q3
FROM demantoid_metrics m
JOIN demantoid_runs r ON r.id = m.run_id
JOIN demantoid_experiments e ON e.id = r.experiment_id
WHERE m.metric_name = 'best_fitness'
    AND r.finished_at IS NOT NULL
GROUP BY experiment, population_size, generation
ORDER BY experiment, population_size, generation
