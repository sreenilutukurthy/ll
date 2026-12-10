with canonical_vendor as 
(
    select *
    from {{ref("STG__TESTING_VENDOR")}}

)
    SELECT VENDOR_NAME , CURRENT_TIMESTAMP AS INSERTED_TS
    FROM 
        canonical_vendor
    where 
        VENDOR_NAME=  '{{var("vendor")}}'