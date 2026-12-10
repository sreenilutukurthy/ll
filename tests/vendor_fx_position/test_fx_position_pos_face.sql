-- POS_FACE			Ensure that POS_FACE  in transform layer is populated  with the value in BUY_AMOUNT if TICKER = BUY_CURRENCY
-- POS_FACE			Ensure that POS_FACE in transform layer is populated  with the value in SELL_AMOUNT * -1  if TICKER <> BUY_CURRENCY and SELL_AMOUNT > 0
-- POS_FACE			Ensure that POS_FACE in transform layer is populated  with the value in SELL_AMOUNT  if TICKER <> BUY_CURRENCY and SELL_AMOUNT < 0


WITH POS_FACE AS
(
    SELECT 
        POST.TICKER , 
        BUY_CURRENCY ,
        SELL_CURRENCY ,
        BUY_AMOUNT ,
        SELL_AMOUNT , 
        POST.POS_FACE
    FROM 
        {{ref("STG__RAW_V_PRE_TRANSFORM_CANONICAL_FX_POSITION")}} PRE 
    LEFT JOIN  
        
        {{ref("STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_FX_POSITION")}} POST ON PRE.UNIQUE_KEY=POST.UNIQUE_KEY

)   ,
RESULTS AS (
SELECT  

        abs(
            case 
                when isnull(ticker,'') = isnull(buy_currency,'') then buy_amount
                when isnull(ticker,'') <> isnull(buy_currency,'') then sell_amount
            end) EXPECTED_RESULT , 
            POS_FACE
    FROM 
            POS_FACE
)
SELECT *
FROM 
    RESULTS
WHERE 
    EXPECTED_RESULT <> POS_FACE