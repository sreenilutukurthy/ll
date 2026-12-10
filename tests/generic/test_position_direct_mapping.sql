{% test position_direct_mapping(model, column_name, source_column, source_model) %}
with table_a as 
(
    select distinct 
        {{ column_name }} as test_column , 
        *
    from {{ model }}    
    where 
        isnull({{ column_name }},'') <>''    
),
table_b as 
(
    select distinct 
        {{ source_column }} as EXPECTED_VALUE ,
        POSITION_ID , 
        ROW_NUM
        
    from {{ ref(source_model) }}
    where isnull({{ source_column }},'') <>''
)
select distinct 
    table_a.{{ column_name }} ,
    EXPECTED_VALUE
from 
    table_a 
left join 
    table_b on table_a.POSITION_ID = table_b.POSITION_ID and 
               table_a.ROW_NUM = table_b.ROW_NUM 

where 
    test_column <> EXPECTED_VALUE

{% endtest %}
