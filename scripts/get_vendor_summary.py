import sqlite3
import pandas as pd
from sqlalchemy import text
import logging
import numpy as np
from ingestion_db import engine  # import engine from ingestion_db

logging.basicConfig(
    filename="logs/get_vendor_summary.log",
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    filemode="a"
)

def create_vendor_summary(db_engine):
    '''This function merges tables and returns vendor sales summary'''
    vendor_sales_summary = pd.read_sql_query("""
        WITH FreightSummary AS (
            SELECT
                VendorNumber,
                SUM(Freight) AS FreightCost
            FROM
                vendor_invoice
            GROUP BY
                VendorNumber
        ),

        PurchaseSummary AS (
            SELECT
                p.VendorNumber,
                p.VendorName,
                p.Brand,
                p.Description,
                p.PurchasePrice,
                pp.Price AS ActualPrice,
                pp.Volume,
                SUM(p.Quantity) AS TotalPurchaseQuantity,
                SUM(p.Dollars) AS TotalPurchaseDollars
            FROM
                purchases p
            JOIN
                purchase_prices pp ON p.Brand = pp.Brand
            WHERE
                p.PurchasePrice > 0
            GROUP BY
                p.VendorNumber, p.VendorName, p.Brand, p.Description, p.PurchasePrice, pp.Price, pp.Volume
        ),

        SalesSummary AS (
            SELECT
                VendorNo,
                Brand,
                SUM(SalesQuantity) AS TotalSalesQuantity,
                SUM(SalesDollars) AS TotalSalesDollars,
                SUM(SalesPrice) AS TotalSalesPrice,
                SUM(ExciseTax) AS TotalExciseTax
            FROM
                sales
            GROUP BY
                VendorNo, Brand
        )

        SELECT
            ps.VendorNumber,
            ps.VendorName,
            ps.Brand,
            ps.Description,
            ps.PurchasePrice,
            ps.ActualPrice,
            ps.Volume,
            ps.TotalPurchaseQuantity,
            ps.TotalPurchaseDollars,
            ss.TotalSalesQuantity,
            ss.TotalSalesDollars,
            ss.TotalSalesPrice,
            ss.TotalExciseTax,
            fs.FreightCost
        FROM
            PurchaseSummary ps
        LEFT JOIN
            SalesSummary ss ON ps.VendorNumber = ss.VendorNo AND ps.Brand = ss.Brand
        LEFT JOIN
            FreightSummary fs ON ps.VendorNumber = fs.VendorNumber
        ORDER BY
            ps.TotalPurchaseDollars DESC
    """, db_engine)

    return vendor_sales_summary


def clean_data(df):
    '''Clean and enrich the data'''
    df['Volume'] = pd.to_numeric(df['Volume'], errors='coerce').fillna(0)
    df.fillna(0, inplace=True)
    
    df['VendorName'] = df['VendorName'].astype(str).str.strip()
    df['Description'] = df['Description'].astype(str).str.strip()

    df['GrossProfit'] = df['TotalSalesDollars'] - df['TotalPurchaseDollars']
    
    df['ProfitMargin'] = np.where(df['TotalSalesDollars'] > 0, (df['GrossProfit'] / df['TotalSalesDollars']) * 100, 0)
    df['StockTurnover'] = np.where(df['TotalPurchaseQuantity'] > 0, df['TotalSalesQuantity'] / df['TotalPurchaseQuantity'], 0)
    df['SalesToPurchaseRatio'] = np.where(df['TotalPurchaseDollars'] > 0, df['TotalSalesDollars'] / df['TotalPurchaseDollars'], 0)

    return df


if __name__ == '__main__':
    # This block is now correctly indented
    conn = sqlite3.connect('inventory.db')

    logging.info('Creating Vendor Summary Table...')
    summary_df = create_vendor_summary(engine)
    logging.info(summary_df.head())

    logging.info('Cleaning Data...')
    clean_df = clean_data(summary_df)
    logging.info(clean_df.head())

    # Step 3: Drop old table and insert new data
    logging.info('Ingesting Data...')
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS Vendor_sales_summary"))

    clean_df.to_sql('Vendor_sales_summary', con=engine, if_exists='replace', index=False)
    logging.info('Completed')