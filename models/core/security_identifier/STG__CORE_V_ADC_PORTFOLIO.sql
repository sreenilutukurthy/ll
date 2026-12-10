with STG__CORE_V_ADC_PORTFOLIO AS
(
    SELECT * 
    FROM
        
        {{ source("CORE", 'V_ADC_PORTFOLIO') }}
)
SELECT *
FROM 
    STG__CORE_V_ADC_PORTFOLIO
