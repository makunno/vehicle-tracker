import sqlite3
conn = sqlite3.connect('C:/Users/sk8er/vehicle_tracker/data.db')
c = conn.cursor()
c.execute('SELECT vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, SUM(packet_count) as total_packets, gate_pass_no, mpc_staff, entry_date FROM entries GROUP BY vehicle_no, entry_date')
rows = c.fetchall()
print('Rows:', len(rows))
for row in rows[:5]:
    print(row)
conn.close()