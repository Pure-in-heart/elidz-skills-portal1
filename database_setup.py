from config import Config

def create_database():
    try:
        # Try using PyMySQL first (what's in requirements.txt)
        import pymysql
        conn = pymysql.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD
        )
        cursor = conn.cursor()
        
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB}")
        print(f"Database '{Config.MYSQL_DB}' created successfully!")
        
        cursor.close()
        conn.close()
        
    except ImportError:
        # Fallback to mysql.connector if PyMySQL not available
        try:
            import mysql.connector
            conn = mysql.connector.connect(
                host=Config.MYSQL_HOST,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD
            )
            cursor = conn.cursor()
            
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DB}")
            print(f"Database '{Config.MYSQL_DB}' created successfully!")
            
            cursor.close()
            conn.close()
            
        except ImportError:
            print("Error: Neither PyMySQL nor mysql-connector-python is installed.")
            print("Please install one of them using:")
            print("  python -m pip install pymysql")
            print("  OR")
            print("  python -m pip install mysql-connector-python")
            return
    
    print("Database setup completed!")

if __name__ == '__main__':
    create_database()