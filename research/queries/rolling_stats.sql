WITH buckets AS (
    SELECT
        time_bucket('1 millisecond', time) AS bucket,
        AVG(metric_value) AS fitness
    FROM demantoid_metrics
    WHERE run_id = 2
        AND metric_name = 'best_fitness'
    GROUP BY bucket
)
SELECT
    bucket,
    fitness,
    AVG(fitness) OVER w AS rolling_mean,
    STDDEV_SAMP(fitness) OVER w AS rolling_std
FROM buckets
WINDOW w AS (
    ORDER BY bucket
    RANGE BETWEEN INTERVAL '5 milliseconds' PRECEDING
        AND CURRENT ROW
)
ORDER BY bucket;
