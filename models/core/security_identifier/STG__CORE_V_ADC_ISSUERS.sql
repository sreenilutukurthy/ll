with STG_CORE_V_ADC_ISSUERS AS 
(
    SELECT * FROM "uk-sy-blkal-meta_data-asd".[CORE].V_ADC_ISSUERS
    where issuer_id in ('064057','R50774','P05011')

)
SELECT * FROM STG_CORE_V_ADC_ISSUERS