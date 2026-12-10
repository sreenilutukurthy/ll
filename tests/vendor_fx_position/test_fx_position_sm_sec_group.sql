/*********************************************************************************************************
Ensure the PORTFOLIO populates as Look up [SOURCE_ACCOUNT_ID] in PORTFOLIO_IDS table in ADC in column EXT_ACCT_CODE 
and filter by [EXT_TYPE] in ('ALDN', ‘MA', ‘CSTD', ‘INV’, 'OTHR’) and pick the corresponding PORTFOLIO_CODE 
from PORT_GROUP where  PORTFOLIO_GROUP_NAME = 'TS2-G'
*********************************************************************************************************/
with POST_TRANSFORM_CANONICAL_POSITION as (

    select *
    from 
        {{ref("STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_FX_POSITION")}}  POST_TRANSFORM_CANONICAL_POSITION 
)
select SM_SEC_GROUP
from 
    POST_TRANSFORM_CANONICAL_POSITION
WHERE 
    SM_SEC_GROUP != 'FX'