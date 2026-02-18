{{ config(materialized='table') }}

with yearly_counts as (
    select
        county,
        model_year,
        count(*) as registrations
    from {{ ref('stg_ev_registrations') }}
    group by county, model_year
),

with_previous as (
    select
        *,
        lag(registrations) over (
            partition by county order by model_year
        ) as prev_year_registrations
    from yearly_counts
)

select
    county,
    model_year,
    registrations,
    prev_year_registrations,
    registrations - prev_year_registrations as absolute_change,
    round(
        ((registrations - prev_year_registrations)::numeric
         / nullif(prev_year_registrations, 0)) * 100, 2
    ) as pct_change
from with_previous
where prev_year_registrations is not null
order by county, model_year
