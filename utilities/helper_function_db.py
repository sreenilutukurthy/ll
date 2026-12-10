import logging


def insert_into(insert_sql=None, data=None, conn=None):
    try:
        cursor= conn.cursor()
        cursor.executemany(insert_sql,data)
        cursor.commit()
        print(f'Number of rows inserted {str(len(data))}')
    except Exception as e:
        print(e)

def truncate_table(conn, table_name):
    try:
        cursor= conn.cursor()
        # table_name must contain schema.table
        cursor.execute(f'TRUNCATE TABLE {table_name}')
        print(f'Table truncated {table_name}')
        cursor.commit()
    except Exception as e:
        print(e)