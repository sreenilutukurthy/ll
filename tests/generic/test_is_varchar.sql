{% test is_varchar(model, column_name) %}

select 
    table_catalog,
    table_schema,
    table_name,
    column_name,
    data_type
from [{{ model.database }}].information_schema.columns
where table_schema = '{{ model.schema }}'
  and table_name = '{{ model.identifier }}' -- dbt uses .identifier for the table name
  and column_name = '{{ column_name }}'
  -- The test FAILS if it finds a data_type that is NOT a varchar
  and data_type not in ('varchar', 'nvarchar','char')

{% endtest %}