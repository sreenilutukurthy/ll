from pathlib import Path
import sys
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))
from argparse import ArgumentParser as ap

from utilities.azure_blob_utilities import AzureBlobStorage
from utilities.azure_db_connection import AzureDatabaseConnection
from utilities.sql_scripts import tbl_blob_inventory_raw, insert_blob_inventory_sql_raw, upsert_blob_inventory
from utilities.helper_function_db import insert_into , truncate_table


def load_blobs_raw(blob_generator, insert_sql, conn):

    print('Load blobs')
    for blob_batch in blob_generator:
        insert_into(insert_sql=insert_blob_inventory_sql_raw,data=blob_batch,conn=conn)

def upsert_inventory(conn, upsert_blob_inventory):
    try:
        cursor= conn.cursor()
        cursor.execute(upsert_blob_inventory)
        cursor.commit()
        conn.commit()
    except Exception as e:
        print(e)

if __name__=='__main__':

    parser = ap(description="Please provide the environment you wish to run the Automated Tests on\n" \
    "Provide the env in single quotes all lower case. The environments supported include 'dev', 'sys','pp'")
    parser.add_argument('--env',action='store',help="Ensure the value is either 'dev', 'sys','pp'")
    if len(sys.argv)==1:
        
        parser.print_help(sys.stderr)
        sys.exit(1)
    args=parser.parse_args()
    print(args.env)

    env= args.env
    blob_storage= AzureBlobStorage(env, 'storage_account')
    database= AzureDatabaseConnection(env, 'database')
    conn= database.get_database_connection()
    truncate_table(conn=conn , table_name=tbl_blob_inventory_raw)
    page_size=5000
    # Using SAS token now
    # credential= blob_storage.get_credential()
    blob_svc_client= blob_storage.get_blob_service_client_sas(blob_storage.inbound_sas_token)
    cont= blob_storage.get_container_client(blob_svc_client, blob_storage.inbound_container)
    batch_size= 200
    blob_generator = blob_storage.stream_blob_batches(container_client=cont, page_size=batch_size)

    load_blobs_raw(blob_generator=blob_generator,insert_sql=insert_blob_inventory_sql_raw,conn=conn )
    upsert_inventory(conn,upsert_blob_inventory)