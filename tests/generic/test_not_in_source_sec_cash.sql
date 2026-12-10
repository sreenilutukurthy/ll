{% test not_in_source_sec_cash(model, column_name, source_column, source_model) %}
with table_a as 
(
    select distinct 
        {{ column_name }} as test_column , 
        ISNULL(CLIENT_ID,'')+ISNULL(DESC_INSTMT,'')+ISNULL(CURRENCY,'') MATCHING_KEY

    from {{ model }}
    -- Filter out nulls/blanks using SQL Server compatible types
    where {{ column_name }} is not null and
            ltrim(rtrim(cast({{ column_name }} as varchar(max)))) != '' and 
            CD_INSTMT_TYPE = 'CASHCASH'

),

table_b as (
    select distinct {{ source_column }} as ref_column , 
    ISNULL(CLIENT_ID,'')+ISNULL(DESC_INSTMT,'')+ISNULL(CURRENCY,'') MATCHING_KEY
    from {{ ref(source_model) }}
    where {{ source_column }} is not null and 
            CD_INSTMT_TYPE = 'CASHCASH'
)

select distinct 
    test_column
from 
    table_a 
left join 
    table_b on table_a.MATCHING_KEY = table_b.MATCHING_KEY
where 
    (case when test_column <> ref_column  then 0 else 1 end)=0



{% endtest %}
