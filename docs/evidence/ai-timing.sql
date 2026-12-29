-- Run only against the fictional assessment database.
-- SQL stage timings include local validation and retry overhead.
with timing as (
    select job_id, stage,
        extract(epoch from lead(created_at) over (partition by job_id order by id)
            - created_at) as seconds
    from events
), durations as (
    select job_id,
        sum(seconds) filter (where stage='queued') queued_s,
        sum(seconds) filter (where lower(stage) in
            ('analyzing_product','generating_script','generating_storyboard')) model_stage_s,
        sum(seconds) filter (where stage='review') review_s,
        sum(seconds) filter (where stage='simulating_generation') simulated_s,
        sum(seconds) filter (where stage='rendering_video') rendering_s
    from timing group by job_id
)
select j.id, j.status, j.created_at, queued_s, model_stage_s, review_s,
    simulated_s, rendering_s,
    extract(epoch from j.finished_at - j.created_at) elapsed_s,
    octet_length(j.video) bytes,
    exists(select 1 from revisions r where r.job_id=j.id) saved_revision,
    (select string_agg(kind,'+' order by id) from ledger where job_id=j.id) ledger
from jobs j left join durations d on d.job_id=j.id
where j.mode='ai' order by j.created_at;
