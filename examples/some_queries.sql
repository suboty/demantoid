-- get all experiments
select * from demantoid_experiments;

-- get all runs
select
	e.name as experiment,
	r.id as run_id,
	r.parameters,
    r.started_at,
    r.finished_at,
    r.finished_at - r.started_at as duration
from demantoid_runs r
join demantoid_experiments e on e.id = r.experiment_id
order by r.id;

-- get parameters for one run
select jsonb_pretty(parameters)
from demantoid_runs
order by id
limit 1;

-- get recorded metrics
select
	run_id,
	pop_id as population_id,
	metric_name,
    round(metric_value::numeric, 2) as metric_value
from demantoid_metrics
where run_id = 1
order by 1, 2, 3
limit 30;

-- count metrics by run
select
	run_id,
	metric_name,
	count(*) as observations,
    min(pop_id) as first_generation, max(pop_id) as last_generation
from demantoid_metrics
group by 1, 2
order by 1, 2;

-- create a view for experiment results
create or replace view evolution_metrics as
select
	e.id as experiment_id,
	e.name as experiment,
    r.id as run_id,
    r.parameters,
    r.started_at,
    r.finished_at,
    m.time,
    m.pop_id as generation,
    m.metric_name,
    m.metric_value as value
from demantoid_metrics m
join demantoid_runs r on r.id = m.run_id
join demantoid_experiments e on e.id = r.experiment_id;

-- inspect the view
select * from evolution_metrics limit 10;

-- basic analytics

-- count all metrics
select count(*) from demantoid_metrics;

-- count runs by experiment
select
	e.name as experiment,
	count(r.id) as runs
from demantoid_experiments e
left join demantoid_runs r on r.experiment_id = e.id
group by 1;

-- get metric names
select distinct metric_name from demantoid_metrics;

-- get unique configurations
select distinct parameters from demantoid_runs;

-- get descriptive statistics
select metric_name, min(value) as minimum, max(value) as maximum,
    avg(value) as mean, stddev_samp(value) as std
from evolution_metrics
where run_id = 1
group by metric_name;

-- get fitness quartiles
select
    percentile_cont(0.25) within group (order by value) as q1,
    percentile_cont(0.50) within group (order by value) as median,
    percentile_cont(0.75) within group (order by value) as q3
from evolution_metrics
where run_id = 1 and metric_name = 'best_fitness';

-- get average run duration
select
	e.name as experiment,
    avg(r.finished_at - r.started_at) as avg_duration
from demantoid_runs r
join demantoid_experiments e on e.id = r.experiment_id
where r.finished_at is not null
group by e.name;

-- timescaledb analytics

-- get initial and final fitness
select
	run_id,
	first(metric_value, pop_id) as initial_fitness,
    last(metric_value, pop_id) as final_fitness
from demantoid_metrics
where metric_name = 'best_fitness'
group by run_id
order by run_id;

-- calculate fitness improvement
select
	run_id,
    first(metric_value, pop_id) - last(metric_value, pop_id) as improvement
from demantoid_metrics
where metric_name = 'best_fitness'
group by run_id
order by run_id;

-- aggregate fitness by 100 generations
select
	time_bucket(100, pop_id) as bucket,
    min(metric_value) as best,
    avg(metric_value) as mean
from demantoid_metrics
where run_id = 1 and metric_name = 'best_fitness'
group by bucket
order by bucket;

-- aggregate fitness by recording time
select
	time_bucket('10 milliseconds', time) as bucket,
    min(metric_value) as best,
    avg(metric_value) as mean
from demantoid_metrics
where run_id = 1 and metric_name = 'best_fitness'
group by bucket
order by bucket;

-- count recorded metrics per second
select
	time_bucket('1 second', time) as bucket,
    count(*) as metrics_per_second
from demantoid_metrics
group by bucket
order by bucket;

-- get final fitness and latest recording time
select
	run_id,
	last(metric_value, pop_id) as final_fitness,
    max(time) as latest_timestamp
from demantoid_metrics
where metric_name = 'best_fitness'
group by run_id
order by run_id;

-- gap filling

-- generate missing time buckets
select
	time_bucket_gapfill('10 milliseconds', time) as bucket,
    avg(metric_value) as fitness
from demantoid_metrics
where run_id = 1 and metric_name = 'best_fitness'
    and time >= (select min(time) from demantoid_metrics where run_id = 1)
    and time <= (select max(time) from demantoid_metrics where run_id = 1)
group by bucket
order by bucket;

-- fill gaps with the last observed value
select
	time_bucket_gapfill('10 milliseconds', time) as bucket,
    locf(avg(metric_value)) as fitness
from demantoid_metrics
where run_id = 1 and metric_name = 'best_fitness'
    and time >= (select min(time) from demantoid_metrics where run_id = 1)
    and time <= (select max(time) from demantoid_metrics where run_id = 1)
group by bucket
order by bucket;

-- hypertable management

-- get all hypertables
select * from timescaledb_information.hypertables;

-- get hypertable dimensions
select * from timescaledb_information.dimensions;

-- get hypertable chunks
select * from timescaledb_information.chunks
where hypertable_name = 'demantoid_metrics';

-- get chunk names
select show_chunks('demantoid_metrics');

-- get total hypertable size
select pg_size_pretty(hypertable_size('demantoid_metrics'));

-- get detailed hypertable size
select
	pg_size_pretty(table_bytes) as table_size,
    pg_size_pretty(index_bytes) as index_size,
    pg_size_pretty(toast_bytes) as toast_size,
    pg_size_pretty(total_bytes) as total_size
from hypertable_detailed_size('demantoid_metrics');

-- get size of each chunk
select
	chunk_name,
	pg_size_pretty(total_bytes) as chunk_size
from chunks_detailed_size('demantoid_metrics')
order by total_bytes desc;

-- estimate number of records
select approximate_row_count('demantoid_metrics');

-- continuous aggregates

-- create a continuous aggregate
create materialized view if not exists fitness_summary
with (timescaledb.continuous) as
select
    time_bucket('10 milliseconds', time) as bucket,
    run_id, metric_name, count(*) as observations,
    min(metric_value) as minimum, max(metric_value) as maximum,
    avg(metric_value) as mean
from demantoid_metrics
group by bucket, run_id, metric_name
with no data;

-- refresh the aggregate (run outside an explicit transaction)
call refresh_continuous_aggregate('fitness_summary', null, null);

-- query precomputed statistics
select * from fitness_summary
where run_id = 1 and metric_name = 'best_fitness'
order by bucket;

-- get continuous aggregates
select * from timescaledb_information.continuous_aggregates;

-- get continuous aggregate storage size
select pg_size_pretty(hypertable_size('fitness_summary'));

-- compare query performance

-- aggregate raw metrics
explain (analyze, buffers)
select
    time_bucket('10 milliseconds', time) as bucket,
    avg(metric_value) as mean
from demantoid_metrics
where run_id = 1 and metric_name = 'best_fitness'
group by bucket
order by bucket;

-- read precomputed metrics
explain (analyze, buffers)
select bucket, mean
from fitness_summary
where run_id = 1 and metric_name = 'best_fitness'
order by bucket;
