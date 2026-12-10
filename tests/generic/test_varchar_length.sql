{% test varchar_length(model, column_name, max_length) %}

select
    {{ column_name }}
from {{ model }}
-- SQL Server uses LEN() instead of LENGTH()
where len({{ column_name }}) > {{ max_length }}

{% endtest %}
