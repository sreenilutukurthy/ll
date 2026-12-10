{% test is_position_null(model, column_name) %}

with table_a as 
(
    select distinct {{ column_name }}
    from {{ model }}
)
select 
    {{ column_name }}
from 
    table_a
where 
    isnull({{ column_name }},'')<>''

    {% endtest %}