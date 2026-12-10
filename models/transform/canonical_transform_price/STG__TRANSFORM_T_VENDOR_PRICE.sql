with STG__TRANSFORM_T_VENDOR_PRICE AS
(
    SELECT * 
    FROM
        {{ source("TRANSFORM", 'T_VENDOR_PRICE') }}
    {{source_filter()}}        
)
SELECT *
FROM 
    STG__TRANSFORM_T_VENDOR_PRICE