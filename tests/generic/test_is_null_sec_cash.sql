{% test is_null_sec_cash(model, column_name) %}

with table_a as 
(
    select distinct {{ column_name }}
    from {{ model }}
    where CLIENT_SEC_TYPE LIKE '%CASH%'
)
select 
    {{ column_name }}
from 
    table_a
where 
    isnull({{ column_name }},'')<>''

    {% endtest %}