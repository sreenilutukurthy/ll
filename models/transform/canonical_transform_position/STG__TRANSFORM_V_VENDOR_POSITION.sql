with STG__TRANSFORM_V_VENDOR_POSITION AS
(
    SELECT * 
    FROM
        {{ source("TRANSFORM", 'V_VENDOR_POSITION') }}
    {{source_filter()}}        
)
SELECT *
FROM 
    STG__TRANSFORM_V_VENDOR_POSITION
WHERE 
    SM_SEC_TYPE <> 'FX'