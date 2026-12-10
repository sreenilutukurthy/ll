from pathlib import Path
from utilities.config_reader import read_config
import pyodbc

class AzureDatabaseConnection:

    def __init__(self, env, config_section):

        self.config = read_config(env)[config_section]
        self.server = self.config['server']
        self.database= self.config['database']
        self.driver= self.config['driver']
        self.authentication = self.config['authentication']
        self.encrypt= self.config['encrypt']
        self.trust_server_certificate= self.config['trust_server_certificate']      

    def get_connection_string(self):
        conn_string= (f"DRIVER={{{self.driver}}};"
                      f"SERVER={self.server};"
                      f"DATABASE={self.database};"
                      f"TrustServerCertificate={self.trust_server_certificate};"
                      f"Encrypt={self.encrypt};"
                      f"Authentication={self.authentication};"
                      )
        return conn_string

    def get_database_connection(self):

        try:
            conn_string= self.get_connection_string()   
            connection = pyodbc.connect(conn_string)
            with connection.cursor() as cur:
                cur.execute('SELECT 1')
                cur.fetchone()
            return connection

        except Exception as e:
            print(f'Failed to get database connection {e}')
            return False

# a= AzureDatabaseConnection('dev', 'database')
# print(a.config['server'])

# c= a.get_database_connection()

# print(c)

