import configparser
import psycopg2
from sql_queries import create_table_queries, drop_table_queries


def drop_tables(cur, conn):
    """
    Drop all tables defined in drop_table_queries list.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    for query in drop_table_queries:
        try:
            cur.execute(query)
            conn.commit()
            print(f"Successfully dropped table: {query.split()[4]}")
        except psycopg2.Error as e:
            print(f"Error dropping table: {e}")
            conn.rollback()


def create_tables(cur, conn):
    """
    Create all tables defined in create_table_queries list.
    
    Args:
        cur: Database cursor
        conn: Database connection
    """
    for query in create_table_queries:
        try:
            cur.execute(query)
            conn.commit()
            # Extract table name from CREATE TABLE statement
            table_name = query.split()[2].split('(')[0]
            print(f"Successfully created table: {table_name}")
        except psycopg2.Error as e:
            print(f"Error creating table: {e}")
            conn.rollback()


def main():
    """
    Main function to:
    1. Read database configuration
    2. Connect to Redshift cluster
    3. Drop existing tables
    4. Create new tables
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
        
        # Drop existing tables
        print("\nDropping existing tables...")
        drop_tables(cur, conn)
        
        # Create new tables
        print("\nCreating new tables...")
        create_tables(cur, conn)
        
        print("\nAll tables created successfully!")
        
    except psycopg2.Error as e:
        print(f"Error connecting to database: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        if conn:
            conn.close()
            print("Database connection closed")


if __name__ == "__main__":
    main()