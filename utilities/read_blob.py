from pathlib import Path
import sys
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))
from utilities import parse_camt053
from utilities.azure_db_connection import AzureDatabaseConnection
from utilities.azure_blob_utilities import AzureBlobStorage
from argparse import ArgumentParser
from utilities.sql_scripts import select_blob_inventory_sql
import io, pandas as pd


# Get Det Blob details from SQL database
# Retrieve Blob/Blobs from Azure



def get_blob_details(blob_inventory_id, conn, sql):
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        results = cursor.fetchall()
        conn.close()
        return results
    except Exception as e:
        print(f'Error retrieveing the blob details {e}')

def read_blob(blob_details, blob_storage,blob_svc_client):
    """blob details contains the following acciunt url, container name and blob name"""
    # print(blob_details[2])
    # print(blob_details[1])
    
    # print(blob_storage.containers)
    # quit()
    data = blob_storage.get_blob(blob_svc_client=blob_svc_client,
                                 blob_name=blob_details[2],# the Blob path
                                 container_name=blob_details[1]) #Container name

    file_path = blob_details[2].lower()
    if file_path.endswith('.xml'):
        data_in = parse_camt053.parse_camt053_to_df(io.BytesIO(data))
        # print("xml data parse ", data_in)

    elif file_path.endswith('.csv'):
        encodings_to_try = ['utf-8', 'cp1252', 'latin-1']
        data_in = None
        
        for encoding in encodings_to_try:
            try:
                
                data_in = pd.read_csv(io.BytesIO(data), sep=';', dtype=str, encoding=encoding)
                
               
                if len(data_in.columns) <= 1:
                    data_in = pd.read_csv(io.BytesIO(data), sep=',', dtype=str, encoding=encoding)
                
                # print(f"Successfully read CSV using encoding: {encoding}")
                break 
                
            except UnicodeDecodeError:
                continue  
        
        
        if data_in is None:
            raise UnicodeDecodeError(f"Failed to decode CSV file {blob_details[2]} with tried encodings.")

    else:
        raise ValueError(f"Unsupported file format found in blob: {blob_details[2]}")

    # data_in= pd.read_csv(io.BytesIO(data), sep= ';')
    # if len(data_in.columns) <= 1:

    #     data_in = pd.read_csv(io.BytesIO(data), sep=',',engine='python', dtype=str)

    return (data_in,blob_details)

def read_blob_driver(env,blob_id):
    
    data_in= list()
    # env='sys'
    config_section='database'
    azure_sql= AzureDatabaseConnection(env, config_section)
    conn= azure_sql.get_database_connection()

    blob_storage= AzureBlobStorage(env, 'storage_account')
    
    # We have commented out the credential part of the code because we are using the SAS token 
    # credential= blob_storage.get_credential()
    # blob_svc_client= blob_storage.get_blob_service_client(credential)
    blob_svc_client = blob_storage.get_blob_service_client_sas(blob_storage.inbound_sas_token)
    
    # Always return a List of blobs if we are passing multiple or single blob_id's in our request
    _blob_id=','.join(blob_id)
    print('Printing blob id ',_blob_id)
    
    
    blob_details= get_blob_details(blob_inventory_id=blob_id, conn=conn, sql=select_blob_inventory_sql.format(_blob_id))
    if blob_details:
        for blob in blob_details:
                result = read_blob(blob, blob_storage, blob_svc_client)
                data_in.append(result)
                try:
                    file_path = result[1]
                except (IndexError, TypeError):
                    print("Warning: Blob result structure does not match expected format.")


    return data_in, file_path


if __name__=='__main__':

    parser= ArgumentParser(description="""Provide list of Blob Inventory ID's separated by a space""")
    parser.add_argument('--blob_id',action='store', type=str)
    parser.add_argument('--env',action='store', type=str)
    parsed_args= parser.parse_args()

    if parsed_args.blob_id and parsed_args.env:
        blob_id = parsed_args.blob_id.split(' ')
        env = parsed_args.env
        
        data , file_path = read_blob_driver(env,blob_id=blob_id)
        print(f"How many dataframes read {len(data)}")
        # print(f" Type of object returned{data[0][0][1]}")
        # print(f" Type of object returned{data[0][0][0].head()}")
        # print(f"How many columns read {len(data[1][0].columns)}")
        