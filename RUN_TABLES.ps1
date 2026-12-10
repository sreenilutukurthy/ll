Write-Host "Starting dbt run..." -ForegroundColor Cyan

dbt run --select STG__RAW_V_PRE_TRANSFORM_CANONICAL_POSITION
dbt run --select STG__RAW_V_PRE_TRANSFORM_CANONICAL_PRICE
dbt run --select STG__RAW_V_PRE_TRANSFORM_CANONICAL_SECURITY
dbt run --select STG__RAW_V_PRE_TRANSFORM_CANONICAL_SECURITY_CASH
dbt run --select STG__RAW_V_PRE_TRANSFORM_CANONICAL_SECURITY_COMBINED
dbt run --select STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_POSITION
dbt run --select STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_PRICE
dbt run --select STG__TRANSFORM_V_POST_TRANSFORM_CANONICAL_SECURITY



if ($LASTEXITCODE -eq 0) {
    Write-Host "dbt run completed successfully!" -ForegroundColor Green
} else {
    Write-Warning "dbt run failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
