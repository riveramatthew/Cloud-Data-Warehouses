import configparser
import psycopg2
from sql_queries import copy_table_queries, insert_table_queries, validation_queries, analytics_queries


def load_staging_tables(cur, conn):
    """
    Load data from S3 into staging tables using COPY command.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    print("Loading data into staging tables...")
    
    for query in copy_table_queries:
        try:
            print(f"Executing COPY command...")
            cur.execute(query)
            conn.commit()
            
            # Extract table name from COPY command
            table_name = query.split()[1]
            print(f"Successfully loaded data into {table_name}")
            
        except psycopg2.Error as e:
            print(f"Error loading staging table: {e}")
            conn.rollback()
            raise


def insert_tables(cur, conn):
    """
    Insert data from staging tables into analytics tables.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    print("\nInserting data into analytics tables...")
    
    for query in insert_table_queries:
        try:
            print(f"Executing INSERT command...")
            cur.execute(query)
            conn.commit()
            
            # Extract table name from INSERT command
            table_name = query.split()[2]
            print(f"Successfully inserted data into {table_name}")
            
        except psycopg2.Error as e:
            print(f"Error inserting into analytics table: {e}")
            conn.rollback()
            raise


def run_validation_queries(cur, conn):
    """
    Run validation queries to check data loading success.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    print("\n" + "="*60)
    print("DATA VALIDATION RESULTS")
    print("="*60)
    
    for description, query in validation_queries:
        try:
            cur.execute(query)
            result = cur.fetchone()[0]
            print(f"{description:<30} {result:>10,}")
        except psycopg2.Error as e:
            print(f"Error running validation query: {e}")


def run_analytics_queries(cur, conn):
    """
    Run sample analytics queries to demonstrate insights.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    print("\n" + "="*60)
    print("BUSINESS INTELLIGENCE INSIGHTS")
    print("="*60)
    
    for description, query in analytics_queries:
        try:
            print(f"\n{description}")
            print("-" * len(description))
            
            cur.execute(query)
            results = cur.fetchall()
            
            if results:
                for row in results:
                    print(row)
            else:
                print("No results found")
                
        except psycopg2.Error as e:
            print(f"Error running analytics query: {e}")
        except Exception as e:
            print(f"Unexpected error in analytics query: {e}")


def main():
    """
    Main ETL function to:
    1. Connect to Redshift
    2. Load staging tables from S3
    3. Insert data into analytics tables
    4. Run validation and analytics queries
    5. Close connection
    """
    # Read configuration
    config = configparser.ConfigParser()
    config.read('dwh.cfg')

    # Connect to Redshift cluster
    try:
        conn = psycopg2.connect(
            "host={} dbname={} user={} password={} port={}".format(
                config.get('CLUSTER', 'HOST'),
                config.get('CLUSTER', 'DB_NAME'),
                config.get('CLUSTER', 'DB_USER'),
                config.get('CLUSTER', 'DB_PASSWORD'),
                config.get('CLUSTER', 'DB_PORT')
            )
        )
        cur = conn.cursor()
        print("Successfully connected to Redshift cluster")
        
        # Load staging tables
        load_staging_tables(cur, conn)
        
        # Insert into analytics tables
        insert_tables(cur, conn)
        
        # Run validation queries
        run_validation_queries(cur, conn)
        
        # Run sample analytics queries
        run_analytics_queries(cur, conn)
        
        print("\n" + "="*60)
        print("ETL PIPELINE COMPLETED SUCCESSFULLY!")
        print("="*60)
        
    except psycopg2.Error as e:
        print(f"Database error: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        if conn:
            conn.close()
            print("\nDatabase connection closed")


if __name__ == "__main__":
    main()