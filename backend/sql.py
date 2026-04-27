import mysql.connector
import os

conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password=os.getenv("MYSQL_PASSWORD"),
    database='evaluation_results'
)
cursor = conn.cursor()

# Execute the CREATE TABLE command
cursor.execute('''
CREATE TABLE evaluation_results (
    usecase TEXT,
    run TEXT,
    score FLOAT,
    temperature FLOAT,
    tokens INTEGER,
    latency FLOAT
)
''')

# Execute the INSERT commands
data = [
    ('extract_names', 'A', 0.5, 0.3, 103, 1.12),
    ('draft_email', 'A', 0.6, 0.3, 252, 2.5),
    ('summarize_article', 'A', 0.8, 0.3, 350, 4.2),
    ('extract_names', 'B', 0.2, 0.3, 101, 2.85),
    ('draft_email', 'B', 0.4, 0.3, 230, 3.2),
    ('summarize_article', 'B', 0.6, 0.3, 370, 4.2),
    ('extract_names', 'C', 0.7, 0.3, 101, 2.22),
    ('draft_email', 'C', 0.5, 0.3, 221, 2.5),
    ('summarize_article', 'C', 0.1, 0.3, 361, 3.9),
    ('extract_names', 'D', 0.7, 0.5, 120, 3.2),
    ('draft_email', 'D', 0.8, 0.5, 280, 3.4),
    ('summarize_article', 'D', 0.9, 0.5, 342, 4.8)
]

cursor.executemany('INSERT INTO evaluation_results VALUES (?,?,?,?,?,?)', data)

# Commit the changes and close the connection
conn.commit()
conn.close()