{{ config(materialized='table') }}

with source as (
    select * from {{ source('bronze', 'ev_registrations') }}
),

cleaned as (
    select
        trim(vin)                                           as vin,
        trim(county)                                        as county,
        trim(city)                                          as city,
        trim(state)                                         as state,
        left(trim(postal_code), 5)                          as postal_code,
        cast(nullif(trim(model_year), '') as integer)        as model_year,
        upper(trim(make))                                   as make,
        trim(model)                                         as model,
        trim(ev_type)                                       as ev_type,
        trim(cafv_eligibility)                              as cafv_eligibility,
        cast(nullif(trim(electric_range), '') as integer)    as electric_range,
        cast(nullif(trim(base_msrp), '') as numeric)        as base_msrp,
        cast(nullif(trim(legislative_district), '') as integer) as legislative_district,
        cast(nullif(trim(dol_vehicle_id), '') as bigint)    as dol_vehicle_id,
        -- Extract latitude and longitude from "POINT (lng lat)" format
        case
            when vehicle_location like 'POINT%' then
                cast(split_part(trim(both ')' from split_part(vehicle_location, '(', 2)), ' ', 2) as numeric)
        end                                                 as latitude,
        case
            when vehicle_location like 'POINT%' then
                cast(split_part(trim(both ')' from split_part(vehicle_location, '(', 2)), ' ', 1) as numeric)
        end                                                 as longitude,
        trim(electric_utility)                              as electric_utility,
        trim(census_tract_2020)                             as census_tract_2020
    from source
)

select *
from cleaned
where vin is not null
  and model_year is not null
