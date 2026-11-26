SELECT
    pop_id AS generation,
    MAX(metric_value) FILTER (
        WHERE metric_name = 'best_fitness'
    ) AS best,
    MAX(metric_value) FILTER (
        WHERE metric_name = 'mean_fitness'
    ) AS mean,
    MAX(metric_value) FILTER (
        WHERE metric_name = 'worst_fitness'
    ) AS worst
FROM demantoid_metrics
WHERE run_id = 1
GROUP BY pop_id
ORDER BY pop_id
