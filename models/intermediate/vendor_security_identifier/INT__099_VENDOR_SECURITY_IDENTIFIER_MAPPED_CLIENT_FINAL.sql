
with final_union_all as 
(
    select * from {{ref("INT__001_VENDOR_SECURITY_IDENTIFIER_MAPPED_CLIENT_SEDOL")}} union all    
    select * from {{ref("INT__002_VENDOR_SECURITY_IDENTIFIER_MAPPED_CLIENT_CUSIP")}} union all    
    select * from {{ref("INT__003_VENDOR_SECURITY_IDENTIFIER_MAPPED_CLIENT_ISIN")}} union all    
    select * from {{ref("INT__004_VENDOR_SECURITY_IDENTIFIER_MAPPED_CLIENT_NO_CLIENT")}} 
)
SELECT *
FROM 
    final_union_all
    