with STG__TRANSFORM_T_VENDOR_POSITION AS
(
    SELECT * 
    FROM
        {{ source("TRANSFORM", 'T_VENDOR_POSITION') }}
    {{source_filter()}}        
)
SELECT *
FROM 
    STG__TRANSFORM_T_VENDOR_POSITION