SELECT
    pop_id AS generation,
    MAX(metric_value) FILTER (
        WHERE metric_name = 'worst_fitness'
    ) - MIN(metric_value) FILTER (
        WHERE metric_name = 'best_fitness'
    ) AS spread
FROM demantoid_metrics
WHERE run_id = 2
GROUP BY pop_id
ORDER BY pop_id
