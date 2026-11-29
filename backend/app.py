import os
from flask import Flask, request, jsonify, send_from_directory
import sqlite3

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def get_db():
    conn = sqlite3.connect(os.path.join(os.path.dirname(__file__), '..', 'data.db'))
    c = conn.cursor()
    return conn, c

def init_db():
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    conn, c = get_db()
    c.execute('''
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT NOT NULL,
            entry_date TEXT NOT NULL,
            packet_count INTEGER NOT NULL,
            photo_filename TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

@app.route('/', methods=['GET'])
def index():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Vehicle Packet Tracker</title>
        <style>
            body {font-family: system-ui, sans-serif; background: #0f172a; color: #f1f1f1; margin: 0; padding: 20px;}
            .container {max-width: 1200px; margin: 0 auto;}
            .card {background: #1e293b; padding: 24px; border-radius: 12px; margin: 16px 0; border: 1px solid #334155;}
            .stat {font-size: 28px; font-weight: bold; color: #10b980; margin: 4px 0;}
            .table {width: 100%; border-collapse: collapse; margin: 20px 0;}
            .table th, .table td {padding: 12px; border: 1px solid #334155; text-align: left;}
            .table th {background: #0f3460; color: #fff;}
            .table tr:hover {background: #1e293b;}
            .form {display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin: 20px 0;}
            .form-group {display: flex; flex-direction: column; gap: 8px;}
            .form-group label {font-size: 13px; color: #a3b1c1;}
            .form input {padding: 10px; background: #0f3460; border: 1px solid #334155; color: #f1f1f1; border-radius: 6px;}
            .form button {padding: 10px 20px; background: #10b980; color: #0f1a2e; border: none; border-radius: 6px; cursor: pointer; width: 100%;}
            .form button:hover {background: #059669;}
            .search-group {display: flex; gap: 10px; margin-bottom: 20px;}
            .search-input {flex: 1; padding: 10px; background: #0f3460; border: 1px solid #334155; color: #f1f1f1; border-radius: 6px;}
            .btn-search {padding: 10px 20px; background: #6366f1; color: white; border: none; border-radius: 6px; cursor: pointer;}
            .btn-search:hover {background: #4f46e5;}
            .notice {padding: 12px; background: #0e2131; border-radius: 6px; margin: 16px 0; color: #a3b1c1;}
            .error {background: #f87171; color: white; padding: 12px; border-radius: 6px; margin: 16px 0; display: none;}
            .error.show {display: block;}
            .badge {padding: 4px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; text-transform: uppercase;}
            .badge-active {background: rgba(74, 222, 128, 0.2); color: #4ade80;}
        </style>
    </head>
    <body>
    <div class="container">
        <h1>Vehicle Packet Tracker</h1>

        <!-- Search Section -->
        <div class="card">
            <h2 style="margin-top: 0;">Search Vehicles</h2>
            <div class="search-group">
                <input type="text" id="search-vehicle" placeholder="Search vehicle ID..." oninput="searchVehicles()">
                <button class="btn-search" onclick="searchVehicles()">Search</button>
                <button onclick="loadDashboard()" style="padding: 10px 20px; background: #334155; color: white; border: none; border-radius: 6px; cursor: pointer;">Clear</button>
            </div>
        </div>

        <!-- Stats Section -->
        <div class="card" id="stats-card">
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;">
                <div><div class="stat" id="total-vehicles">Loading...</div>Vehicles</div>
                <div><div class="stat" id="total-packets">Loading...</div>Packets</div>
                <div><div class="stat" id="total-entries">Loading...</div>Entries</div>
            </div>
        </div>

        <!-- Vehicles Table -->
        <div class="card">
            <h2 style="margin-top: 0;">Vehicle Packet Loads</h2>
            <table class="table">
                <thead><tr><th>Vehicle ID</th><th>Total Packets</th></tr></thead>
                <tbody id="vehicle-table"></tbody>
            </table>
        </div>

        <!-- Add New Entry -->
        <div class="card">
            <h2 style="margin-top: 0;">Add New Data Point</h2>
            <form id="add-data-form" class="form">
                <div class="form-group">
                    <label>Vehicle ID</label>
                    <input id="new-vehicle" type="text" placeholder="e.g. HR55AU9547" required>
                </div>
                <div class="form-group">
                    <label>Packets</label>
                    <input id="new-packets" type="number" min="0" required>
                </div>
                <div class="form-group">
                    <label>Date (YYYY-MM-DD)</label>
                    <input id="new-date" type="date" required>
                </div>
                <button type="submit">Add Entry</button>
            </form>
        </div>

        <div class="notice" id="notice"></div>
        <div class="error" id="error" role="alert"></div>
    </div>

    <script>
        // Initialize date field with today's date
        document.getElementById('new-date').value = new Date().toISOString().split('T')[0];

        async function loadDashboard() {
            try {
                const statsResp = await fetch('/stats');
                const stats = await statsResp.json();

                const totalVehicles = stats.length;
                const totalPackets = stats.reduce((s, v) => s + v.total_packets, 0);
                document.getElementById('total-vehicles').textContent = totalVehicles;
                document.getElementById('total-packets').textContent = totalPackets.toLocaleString();
                document.getElementById('total-entries').textContent = totalVehicles;

                const tbody = document.getElementById('vehicle-table');
                tbody.innerHTML = '';
                stats.sort((a, b) => b.total_packets - a.total_packets).forEach(v => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = '<td>' + v.vehicle_id + '</td><td>' + v.total_packets + '</td>';
                    tbody.appendChild(tr);
                });

                if (stats.length === 0) {
                    showNotice('No vehicle data yet. Add your first entry above!');
                } else {
                    hideNotice();
                }
            } catch (e) {
                console.error(e);
                showError('Failed to load data: ' + e.message);
            }
        }

        async function searchVehicles() {
            const searchTerm = document.getElementById('search-vehicle').value.trim();
            if (!searchTerm) {
                loadDashboard();
                return;
            }

            try {
                const resp = await fetch('/search?vehicle_id=' + encodeURIComponent(searchTerm));
                const results = await resp.json();

                const tbody = document.getElementById('vehicle-table');
                tbody.innerHTML = '';

                if (results.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="2" style="text-align:center; color:#a3b1c1;">No vehicles found</td></tr>';
                } else {
                    results.forEach(v => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = '<td>' + v.vehicle_id + '</td><td>' + v.total_packets + '</td>';
                        tbody.appendChild(tr);
                    });
                }

                document.getElementById('total-vehicles').textContent = results.length;
                const totalPackets = results.reduce((s, v) => s + v.total_packets, 0);
                document.getElementById('total-packets').textContent = totalPackets.toLocaleString();
                document.getElementById('total-entries').textContent = results.length;
            } catch (e) {
                console.error(e);
                showError('Search failed: ' + e.message);
            }
        }

        async function addEntry(e) {
            e.preventDefault();
            const vid = document.getElementById('new-vehicle').value.trim();
            const pkts = document.getElementById('new-packets').value;
            const date = document.getElementById('new-date').value;
            if (!vid) { showError('Please enter a Vehicle ID'); return; }

            try {
                const resp = await fetch('/add_data', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({vehicle_id: vid, entry_date: date, packet_count: parseInt(pkts) || 0})
                });
                const data = await resp.json();
                if (data.status === 'added') {
                    document.getElementById('new-vehicle').value = '';
                    document.getElementById('new-packets').value = '';
                    loadDashboard();
                    showNotice('Entry added successfully!');
                } else {
                    showError('Error: ' + (data.error || 'Unknown error'));
                }
            } catch (e) {
                showError('Request failed: ' + e.message);
                console.error(e);
            }
        }

        function showNotice(msg) {
            const n = document.getElementById('notice');
            n.style.display = 'block';
            n.textContent = msg;
            setTimeout(() => n.style.display = 'none', 5000);
        }

        function showError(msg) {
            const e = document.getElementById('error');
            e.style.display = 'block';
            e.textContent = msg;
        }

        hideNotice = () => document.getElementById('notice').style.display = 'none';

        loadDashboard();
    </script>
    </body>
    </html>
    '''

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

@app.route('/add_data', methods=['POST'])
def add_data():
    data = request.get_json()
    vehicle_id = data.get('vehicle_id')
    entry_date = data.get('entry_date')
    packet_count = data.get('packet_count')
    if not vehicle_id:
        return jsonify({'error': 'vehicle_id is required'}), 400
    conn, c = get_db()
    try:
        c.execute('INSERT INTO entries (vehicle_id, entry_date, packet_count, photo_filename) VALUES (?, ?, ?, ?)', (vehicle_id, entry_date or '', packet_count or 0, None))
        conn.commit()
    finally:
        conn.close()
    return jsonify({'status': 'added'})

@app.route('/stats')
def stats():
    conn, c = get_db()
    c.execute('SELECT vehicle_id, SUM(packet_count) as total_packets FROM entries GROUP BY vehicle_id')
    rows = c.fetchall()
    conn.close()
    return jsonify([{'vehicle_id': r[0], 'total_packets': r[1]} for r in rows])

@app.route('/search')
def search():
    vid = request.args.get('vehicle_id')
    if not vid:
        return jsonify([])
    conn, c = get_db()
    c.execute('SELECT vehicle_id, SUM(packet_count) as total_packets FROM entries WHERE vehicle_id LIKE ? GROUP BY vehicle_id', ('%' + vid + '%',))
    rows = c.fetchall()
    conn.close()
    return jsonify([{'vehicle_id': r[0], 'total_packets': r[1]} for r in rows])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)