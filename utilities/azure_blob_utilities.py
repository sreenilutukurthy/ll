import os, sys
from pathlib import Path
from azure.identity import DefaultAzureCredential, InteractiveBrowserCredential
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import AzureError
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent
sys.path.insert(0, str(parent_dir))
from utilities.config_reader import read_config
from utilities.azure_db_connection import AzureDatabaseConnection
from utilities.helper_function_db import insert_into, truncate_table


# import io, pandas as pd
# 1. Define your storage account URL
# Replace 'youraccountname' with your actual Azure Storage Account name
class AzureBlobStorage:
    def __init__(self, env, config_section):
        self.config=read_config(env)[config_section]
        self.storage_account_name=self.config['storage_account_name']
        self.account_url= self.config['account_url']
        self.inbound_container= self.config['inbound_container']
        self.outbound_container= self.config['outbound_container']
        self.inbound_sas_token= self.config['sas_token']

        # 2. Initialize the token credential
        # This automatically checks environment variables, managed identity, or Azure CLI logins
    def get_credential(self):
        try:
            # credential = DefaultAzureCredential(exclude_interactive_browser_credential=True)
            credential = InteractiveBrowserCredential(enable_support_logging=False, use_authentication_broker=True)
            return credential
        except AzureError as e:
            print(f'Unable to retrieve crederntial: {e}')

    def get_blob_service_client_sas(self, sas_token):
        # 3. Create the BlobServiceClient using the URL and credential
        try:

            account_url = self.account_url
            # Initialize service client
            blob_service_client = BlobServiceClient(account_url, credential=sas_token)

            # Target the inbound container
            # container_client = blob_service_client.get_container_client("inbound")
            # blob_service_client = BlobServiceClient(self.account_url, credential=credential)
            return blob_service_client
        except AzureError as e:
            print(f'Unable to create Blob client: {e}')                        

    def get_blob_service_client(self, credential):
        # 3. Create the BlobServiceClient using the URL and credential
        try:
            blob_service_client = BlobServiceClient(self.account_url, credential=credential)
            return blob_service_client
        except AzureError as e:
            print(f'Unable to create Blob client: {e}')

    

    def get_container_client(self,blob_service_client , container_name):
        """
        Returns Azure Storage Blob Container client
        """

        try:
            container_client = blob_service_client.get_container_client(container=container_name)
            return container_client
        except AzureError as e:
            print(f'Unable to create container client: {e}')
    
    # def list_blobs(self, container_client, results_per_page=5000):
    #     return container_client.list_blobs(results_per_page=results_per_page)

    def stream_blob_batches(self,container_client, page_size=5000):
        """
        Yields chunks (lists) of blob properties page-by-page.
        Azure handles all background continuation tokens automatically.
        """
        from itertools import islice
        # Configure the chunk size on the initial query list request
        blob_pager = container_client.list_blobs(results_per_page=page_size)

        while True:
                # 2. Grab a slice of exactly 'page_size' elements out of the stream
                page_chunk = list(islice(blob_pager, page_size))
                
                # If the chunk is empty, we have hit the end of the container
                if not page_chunk:
                    break
                    
                batch = []
                for blob in page_chunk:
                    if blob.name.count('.') != 0:
                        batch.append((
                            self.config['account_url'] , 
                            blob.container,
                            blob.name,
                            os.path.basename(blob.name),
                            None, 
                            str(blob.size),
                            blob.creation_time.isoformat() if blob.creation_time else None,
                            blob.last_modified.isoformat() if blob.last_modified else None,
                            None,
                            blob.etag,
                            None
                        ))
                    
                if batch:
                    yield batch        

    def get_blob(self, blob_svc_client,blob_name, container_name):
        
        
        # blob_service_client_instance=BlobServiceClient(account_url=STORAGEACCOUNTURL, credential=STORAGEACCOUNTKEY)
        blob_client_instance = blob_svc_client.get_blob_client(container_name, blob_name, snapshot=None)
        
        blob = blob_client_instance.download_blob().readall()
        # df = pd.read_csv(io.BytesIO(blob_data))
        return blob




if __name__=='__main__':

    env= 'sys'
    db_config_section= 'database'    
    db= AzureDatabaseConnection(env, db_config_section)
    db_conn= db.get_database_connection()

    # Azure Blob Instance
    page_size=5000
    az_config_section= 'storage_account'
    blob_storage = AzureBlobStorage(env, az_config_section)

    blob_svc_client= blob_storage.get_blob_service_client_sas(blob_storage.inbound_sas_token)
    print(f'SAS Token: {blob_storage.inbound_sas_token}')
    if blob_svc_client is None:
        credential= blob_storage.get_credential()
        blob_svc_client= blob_storage.get_blob_service_client(credential)
    cont= blob_storage.get_container_client(blob_svc_client, 'inbound')
    print('Got container')
    # print(dir(cont), type(cont))
    b_name= 'landing/westfieldUAE/archive/03082026/westfieldUAE_positions_20260630.csv'


    data = blob_storage.get_blob(blob_svc_client=blob_svc_client,blob_name=b_name,container_name=blob_storage.inbound_container)
    import pandas as pd
    import io
    df= pd.read_csv(io.BytesIO(data))
    print(df.head())
    
    # batch_size= 200

    # blob_generator =     blob_storage.stream_blob_batches(container_client=cont, page_size=batch_size)



    # truncate_table(db_conn,'TESTING.BLOB_INVENTORY')

    # for blob_batch in blob_generator:
        
    #     # Process your batch (e.g., database insertion)
    #     print(f"Retrieved a batch of {len(blob_batch)} blobs.")
    #     for line in blob_batch[:5]:
    #         print(line)
    #     print(f"The token to save for the next run is: {next_token}")  
    
    #     insert_into(insert_sql=insert_sql,data=blob_batch,conn=db_conn)

    # db_conn.commit()
