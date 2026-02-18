{{ config(materialized='table') }}

select
    county,
    city,
    count(*) as cafv_vehicle_count
from {{ ref('stg_ev_registrations') }}
where cafv_eligibility = 'Clean Alternative Fuel Vehicle Eligible'
group by county, city
order by cafv_vehicle_count desc
