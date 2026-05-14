import pyodbc

# Define connection parameters
server = 'your_server_name' 
database = 'your_database'
username = 'your_username'
password = 'your_password'
driver = '{ODBC Driver 18 for SQL Server}' # Ensure this driver is installed

# Create the connection string
conn_str = f'DRIVER={driver};SERVER={server};DATABASE={database};UID={username};PWD={password}'

try:
    # Establish connection
    conn = pyodbc.connect(conn_str)
    print("Login successful!")

    # Close connection
    conn.close()
except Exception as e:
    print(f"Login failed: {e}")
