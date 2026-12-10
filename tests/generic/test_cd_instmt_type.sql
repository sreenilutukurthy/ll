
{% test mapping_cd_instmt_type(model, column_name, source_column, source_model, lov_mapping) %}

with enumeration_mapping as 
(
    SELECT *
    FROM  {{ ref(lov_mapping) }}
    WHERE ENUMERATION_MAPPING_TYPE= 'CLIENT_SEC_TYPE_TO_CD_INSTMT_TYPE_MAPPING'
),
post_canonical_security as 
(
    select distinct 
        {{ column_name }} as test_column , 
        ISNULL(CLIENT_ID,'')+ISNULL(DESC_INSTMT,'')+ISNULL(CURRENCY,'') MATCHING_KEY, 
        [SOURCE],
		[CLIENT_SEC_TYPE],
		[CD_INSTMT_TYPE]
    from {{ model }}
    -- Filter out nulls/blanks using SQL Server compatible types
    where {{ column_name }} is not null and
        ltrim(rtrim(cast({{ column_name }} as varchar(max)))) != '' and
        CD_INSTMT_TYPE <> 'CASHCASH'
),
pre_canonical_security as 
(
    select distinct 
    {{ source_column }} as ref_column , 
    ISNULL(CLIENT_ID,'')+ISNULL(DESC_INSTMT,'')+ISNULL(CURRENCY,'') MATCHING_KEY, 
    [SOURCE], 
    [CLIENT_SEC_TYPE]
    from {{ ref(source_model) }}
    where {{ source_column }} is not null and
    CD_INSTMT_TYPE <> 'CASHCASH'
)

select pre.matching_key , post.matching_key
from 
    pre_canonical_security pre
LEFT JOIN 
    enumeration_mapping em on pre.[source]=em.source_system and
                                pre.client_sec_type = em.source_value
LEFT JOIN
    post_canonical_security post on pre.matching_key=post.matching_key and
                                pre.[source]=post.[source]
where 
    pre.matching_key <> post.matching_key

{% endtest %}
