with get_data as 
(
    select 
        POS_CUR_PAR , 
        POS_FACE
    from 
        {{ref("STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_FX_POSITION")}}
)
SELECT 
    POS_CUR_PAR , POS_FACE
FROM get_data
WHERE 
    POS_CUR_PAR <> POS_FACE