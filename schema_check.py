import sqlite3
conn = sqlite3.connect('C:/Users/sk8er/vehicle_tracker/data.db')
c = conn.cursor()
c.execute('PRAGMA table_info(entries)')
for row in c.fetchall():
    print(row)
conn.close()