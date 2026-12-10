with STG__TESTING_VENDOR AS
(
    SELECT * 
    FROM
        {{ source("TESTING", 'VENDOR') }}
)
SELECT *
FROM 
    STG__TESTING_VENDOR