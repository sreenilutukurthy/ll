# Purpose of this file is to store SQL scripts to be referenced in Python

insert_blob_inventory_sql_raw= """ 
insert into TESTING.BLOB_INVENTORY_RAW
(
    [ACCOUNT_URL], 
    [CONTAINER_NAME], 
    [BLOB_PATH], 
    [FILE_NAME], 
    [FILE_EXTENSION], 
    [FILE_SIZE_BYTES], 
    [BLOB_CREATED_DATE], 
    [BLOB_MODIFIED_DATE], 
    [DISCOVERED_DATE], 
    [ETAG], 
    [INVENTORY_STATUS]
)
values (?,?,?,?,?,?,?,?,?,?,?)
"""

tbl_blob_inventory_raw= 'TESTING.BLOB_INVENTORY_RAW'

in_clause_filter='1,2,3,'
select_blob_inventory_sql="""
SELECT 
    ACCOUNT_URL, 
    CONTAINER_NAME, 
    BLOB_PATH
FROM 
    [TESTING].[BLOB_INVENTORY]
WHERE
    BLOB_INVENTORY_ID IN ({0})
"""

upsert_blob_inventory = """
MERGE INTO [TESTING].BLOB_INVENTORY AS target
USING [TESTING].BLOB_INVENTORY_RAW AS source
ON (target.BLOB_PATH = source.BLOB_PATH) -- The matching criteria
-- If the record does not exist in the target table, insert it, if the record does not exist in source delete it
WHEN NOT MATCHED BY TARGET THEN
    INSERT 
		(ACCOUNT_URL, 
		CONTAINER_NAME, 
		BLOB_PATH, 
		[FILE_NAME],
		FILE_EXTENSION, 
		FILE_SIZE_BYTES, 
		BLOB_CREATED_DATE, 
		BLOB_MODIFIED_DATE, 
		DISCOVERED_DATE, 
		ETAG, 
		INVENTORY_STATUS)
    VALUES
		(source.ACCOUNT_URL, 
		source.CONTAINER_NAME, 
		source.BLOB_PATH, 
		source.[FILE_NAME],
		source.FILE_EXTENSION, 
		source.FILE_SIZE_BYTES, 
		source.BLOB_CREATED_DATE, 
		source.BLOB_MODIFIED_DATE, 
		source.DISCOVERED_DATE, 
		source.ETAG, 
		source.INVENTORY_STATUS)

WHEN NOT MATCHED BY SOURCE THEN
    DELETE;
"""