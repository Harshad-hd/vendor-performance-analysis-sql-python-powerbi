import pandas as pd
import os
from sqlalchemy import create_engine
import logging
import time

# Ensure folders exist
os.makedirs('logs', exist_ok=True)
os.makedirs('data', exist_ok=True)

# Logging config
logging.basicConfig(
    filename='logs/ingestion_db.log',
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    filemode='a'
)

# DB engine (SQLite)
engine = create_engine('sqlite:///inventory.db')

def ingest_large_csv_in_chunks(file_path, table_name, engine, chunk_size=10000):
    try:
        chunk_iter = pd.read_csv(file_path, chunksize=chunk_size)
        for i, chunk in enumerate(chunk_iter):
            if_exists_mode = 'replace' if i == 0 else 'append'
            chunk.to_sql(table_name, con=engine, if_exists=if_exists_mode, index=False)
        logging.info(f'Successfully ingested table: {table_name}')
    except Exception as e:
        logging.error(f'Error ingesting {table_name}: {str(e)}')

def load_raw_data():
    start = time.time()
    
    files = [f for f in os.listdir('data') if f.lower().endswith('.csv')]
    if not files:
        logging.warning('No CSV files found in data folder.')

    for file in files:
        file_path = os.path.join('data', file)
        table_name = os.path.splitext(file)[0]
        logging.info(f'Processing file: {file}')
        ingest_large_csv_in_chunks(file_path, table_name, engine)
    
    end = time.time()
    total_time = (end - start) / 60
    logging.info('---------------Ingestion Complete-----------')
    logging.info(f'Total Time Taken: {total_time:.2f} minutes')

if __name__ == '__main__':
    load_raw_data()
