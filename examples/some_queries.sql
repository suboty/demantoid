-- get all experiments
select * from demantoid_experiments;

-- get all runs of experiments
select
    e.name as experiment,
    r.id as run_id,
    r.parameters,
    r.started_at,
    r.finished_at,
    r.finished_at - r.started_at as duration
from demantoid_runs r
join demantoid_experiments e
    on e.id = r.experiment_id
order by r.id
;

-- get parameters for one run
select jsonb_pretty(r.parameters)
from demantoid_runs r
limit 1
;

-- get examples of writed metrics
select
	run_id,
	pop_id as population_id,
	metric_name,
	round(metric_value::numeric, 2) as metric_value
from demantoid_metrics
where dm.run_id = 1
order by 1, 2, 3
limit 30
;

-- get count of all metrics by run
select
    run_id,
    metric_name,
    count(*) as observations,
    min(pop_id) as first_generation,
    max(pop_id) as last_generation
from demantoid_metrics
group by 1, 2
order by 1, 2
;

-- create view for all experiments results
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
join demantoid_runs r
    on r.id = m.run_id
join demantoid_experiments e
    on e.id = r.experiment_id
;

-- see created view
select *
from evolution_metrics
limit 10
;
