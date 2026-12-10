with STG__TRANSFORM_V_VENDOR_SECURITY AS
(
    SELECT * 
    FROM
        {{ source("TRANSFORM", 'V_VENDOR_SECURITY') }}
    {{source_filter()}}        
)
SELECT *
FROM 
    STG__TRANSFORM_V_VENDOR_SECURITY