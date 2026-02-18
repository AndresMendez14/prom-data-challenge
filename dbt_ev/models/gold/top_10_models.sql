{{ config(materialized='table') }}

select
    make,
    model,
    count(*) as registration_count
from {{ ref('stg_ev_registrations') }}
group by make, model
order by registration_count desc
limit 10
