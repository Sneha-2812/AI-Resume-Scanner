import mysql.connector

try:
    # Connect to MySQL Server (without specifying a database)
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="1234" # Updated password
    )
    cursor = conn.cursor()

    # Read the SQL file
    with open('database.sql', 'r') as file:
        sql_file = file.read()

    # Split the file into separate commands
    sql_commands = sql_file.split(';')

    # Execute each command
    for command in sql_commands:
        if command.strip():
            cursor.execute(command)
            
    conn.commit()
    cursor.close()
    conn.close()
    print("✅ Database successfully created and setup!")

except mysql.connector.Error as err:
    print(f"❌ MySQL Error: {err}")
    print("Make sure your MySQL server (like XAMPP) is turned ON!")
except Exception as e:
    print(f"❌ Error: {e}")
