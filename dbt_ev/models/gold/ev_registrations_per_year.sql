{{ config(materialized='table') }}

select
    model_year,
    count(*) as total_registrations
from {{ ref('stg_ev_registrations') }}
group by model_year
order by model_year
