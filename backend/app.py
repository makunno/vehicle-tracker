import os
from flask import Flask, request, jsonify, send_from_directory
import sqlite3
import openpyxl
from io import BytesIO

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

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
            vehicle_no TEXT NOT NULL,
            entry_date TEXT NOT NULL,
            packet_count INTEGER NOT NULL,
            photo_filename TEXT,
            driver_name TEXT,
            vehicle_type TEXT,
            route TEXT,
            in_time TEXT,
            out_time TEXT,
            rto TEXT,
            gate_pass_no TEXT,
            mpc_staff TEXT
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
            .container {max-width: 1400px; margin: 0 auto;}
            .card {background: #1e293b; padding: 24px; border-radius: 12px; margin: 16px 0; border: 1px solid #334155;}
            .stat {font-size: 28px; font-weight: bold; color: #10b980; margin: 4px 0;}
            .table {width: 100%; border-collapse: collapse; margin: 20px 0;}
            .table th, .table td {padding: 12px; border: 1px solid #334155; text-align: left; font-size: 13px;}
            .table th {background: #0f3460; color: #fff;}
            .table tr:hover {background: #1e293b;}
            .form {display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 20px 0;}
            .form-group {display: flex; flex-direction: column; gap: 8px;}
            .form-group label {font-size: 12px; color: #a3b1c1;}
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
        </style>
    </head>
    <body>
    <div class="container">
        <h1>Vehicle Packet Tracker</h1>
        <div class="card">
            <h2 style="margin-top: 0;">Search Vehicles</h2>
            <div class="search-group">
                <input type="text" id="search-vehicle" placeholder="Search vehicle ID..." oninput="searchVehicles()">
                <input type="date" id="filter-date" onchange="searchVehicles()">
                <button class="btn-search" onclick="searchVehicles()">Search</button>
                <button onclick="loadDashboard()" style="padding: 10px 20px; background: #334155; color: white; border: none; border-radius: 6px; cursor: pointer;">Clear</button>
            </div>
        </div>
        <div class="card" id="stats-card">
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;">
                <div><div class="stat" id="total-vehicles">Loading...</div>Vehicles</div>
                <div><div class="stat" id="total-packets">Loading...</div>Packets</div>
                <div><div class="stat" id="total-entries">Loading...</div>Entries</div>
            </div>
        </div>
        <div class="card">
            <h2 style="margin-top: 0;">Vehicle Packet Loads</h2>
            <table class="table">
                <thead><tr><th>Vehicle ID</th><th>Driver Name</th><th>Vehicle Type</th><th>Route</th><th>In Time</th><th>Out Time</th><th>RTO</th><th>Total Packets</th><th>Gate Pass</th><th>MPC Staff</th><th>Date</th></tr></thead>
                <tbody id="vehicle-table"></tbody>
            </table>
        </div>
        <div class="card">
            <h2 style="margin-top: 0;">Add New Data Point</h2>
            <form id="add-data-form" class="form">
                <div class="form-group"><label>Vehicle ID</label><input id="vehicle-no" type="text" placeholder="e.g. HR55AU9547" required></div>
                <div class="form-group"><label>Driver Name</label><input id="driver-name" type="text" placeholder="Driver Name"></div>
                <div class="form-group"><label>Vehicle Type</label><input id="vehicle-type" type="text" placeholder="Vehicle Type"></div>
                <div class="form-group"><label>Route</label><input id="route" type="text" placeholder="Route"></div>
                <div class="form-group"><label>In Time</label><input id="in-time" type="text" placeholder="HH:MM"></div>
                <div class="form-group"><label>Out Time</label><input id="out-time" type="text" placeholder="HH:MM"></div>
                <div class="form-group"><label>RTO</label><input id="rto" type="text" placeholder="RTO"></div>
                <div class="form-group"><label>Packets</label><input id="packets" type="number" min="0" required></div>
                <div class="form-group"><label>Gate Pass No.</label><input id="gate-pass" type="text" placeholder="Gate Pass No."></div>
                <div class="form-group"><label>MPC Staff</label><input id="mpc-staff" type="text" placeholder="MPC Staff"></div>
                <div class="form-group"><label>Date (YYYY-MM-DD)</label><input id="entry-date" type="date" required></div>
                <button type="submit">Add Entry</button>
            </form>
        </div>
        <div class="card">
            <h2 style="margin-top: 0;">Bulk Upload from Excel</h2>
            <p style="color: #a3b1c1; font-size: 13px; margin-bottom: 12px;">Upload an Excel file (.xlsx or .xls) with columns: S. NO., VEHICLE NO., NAME OF DRIVER, VEHICLE TYPE, ROUTE, IN TIME, OUT TIME, RTO, NO. OF PKTS, GATE PASS NO., MPC STAFF</p>
            <form id="bulk-upload-form" class="form">
                <div class="form-group" style="grid-column: 1 / -1;">
                    <label>Excel File</label>
                    <input type="file" id="excel-file" accept=".xlsx,.xls" required>
                </div>
                <div class="form-group" style="grid-column: 1 / -1;">
                    <button type="submit">Upload & Import</button>
                </div>
            </form>
            <div id="upload-progress" style="margin-top: 10px; font-size: 13px; color: #a3b1c1;"></div>
        </div>
        <div class="notice" id="notice"></div>
        <div class="error" id="error" role="alert"></div>
    </div>

    <script>
        document.getElementById('entry-date').value = new Date().toISOString().split('T')[0];
        async function loadDashboard() {
            const dateFilter = document.getElementById('filter-date').value;
            try {
                const url = dateFilter ? '/stats?date=' + encodeURIComponent(dateFilter) : '/stats';
                const statsResp = await fetch(url);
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
                    tr.innerHTML = '<td>' + v.vehicle_no + '</td><td>' + (v.driver_name || '-') + '</td><td>' + (v.vehicle_type || '-') + '</td><td>' + (v.route || '-') + '</td><td>' + (v.in_time || '-') + '</td><td>' + (v.out_time || '-') + '</td><td>' + (v.rto || '-') + '</td><td>' + v.total_packets + '</td><td>' + (v.gate_pass_no || '-') + '</td><td>' + (v.mpc_staff || '-') + '</td><td>' + (v.entry_date || '-') + '</td>';
                    tbody.appendChild(tr);
                });
                if (stats.length === 0) showNotice('No vehicle data yet. Add your first entry above!');
                else hideNotice();
            } catch (e) { console.error(e); showError('Failed to load data: ' + e.message); }
        }
        async function searchVehicles() {
            const searchTerm = document.getElementById('search-vehicle').value.trim();
            const dateFilter = document.getElementById('filter-date').value;
            if (!searchTerm && !dateFilter) { loadDashboard(); return; }
            try {
                let url = '/search?vehicle_no=' + encodeURIComponent(searchTerm);
                if (dateFilter) url += '&date=' + encodeURIComponent(dateFilter);
                const resp = await fetch(url);
                const results = await resp.json();
                const tbody = document.getElementById('vehicle-table');
                tbody.innerHTML = '';
                if (results.length === 0) tbody.innerHTML = '<tr><td colspan="11" style="text-align:center; color:#a3b1c1;">No vehicles found</td></tr>';
                else results.forEach(v => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = '<td>' + v.vehicle_no + '</td><td>' + (v.driver_name || '-') + '</td><td>' + (v.vehicle_type || '-') + '</td><td>' + (v.route || '-') + '</td><td>' + (v.in_time || '-') + '</td><td>' + (v.out_time || '-') + '</td><td>' + (v.rto || '-') + '</td><td>' + v.total_packets + '</td><td>' + (v.gate_pass_no || '-') + '</td><td>' + (v.mpc_staff || '-') + '</td><td>' + (v.entry_date || '-') + '</td>';
                    tbody.appendChild(tr);
                });
                document.getElementById('total-vehicles').textContent = results.length;
                const totalPackets = results.reduce((s, v) => s + v.total_packets, 0);
                document.getElementById('total-packets').textContent = totalPackets.toLocaleString();
                document.getElementById('total-entries').textContent = results.length;
            } catch (e) { console.error(e); showError('Search failed: ' + e.message); }
        }
        async function addEntry(e) {
            e.preventDefault();
            const vehicleId = document.getElementById('vehicle-no').value.trim();
            const pkts = document.getElementById('packets').value;
            const date = document.getElementById('entry-date').value;
            if (!vehicleId) { showError('Please enter a Vehicle ID'); return; }
            try {
                const resp = await fetch('/add_data', {
                    method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        vehicle_no: vid, entry_date: date, packet_count: parseInt(pkts) || 0,
                        driver_name: document.getElementById('driver-name').value,
                        vehicle_type: document.getElementById('vehicle-type').value,
                        route: document.getElementById('route').value,
                        in_time: document.getElementById('in-time').value,
                        out_time: document.getElementById('out-time').value,
                        rto: document.getElementById('rto').value,
                        gate_pass_no: document.getElementById('gate-pass').value,
                        mpc_staff: document.getElementById('mpc-staff').value
                    })
                });
                const data = await resp.json();
                if (data.status === 'added') {
                    document.getElementById('add-data-form').reset();
                    document.getElementById('entry-date').value = new Date().toISOString().split('T')[0];
                    loadDashboard();
                    showNotice('Entry added successfully!');
                } else { showError('Error: ' + (data.error || 'Unknown error')); }
            } catch (e) { showError('Request failed: ' + e.message); }
        }
        async function bulkUpload(e) {
            e.preventDefault();
            const fileInput = document.getElementById('excel-file');
            if (!fileInput.files.length) { showError('Please select an Excel file'); return; }
            
            const progressDiv = document.getElementById('upload-progress');
            progressDiv.textContent = 'Uploading and processing...';
            progressDiv.style.color = '#6366f1';
            
            const formData = new FormData();
            formData.append('file', fileInput.files[0]);
            
            try {
                const resp = await fetch('/bulk_upload', {
                    method: 'POST',
                    body: formData
                });
                const data = await resp.json();
                if (data.status === 'completed') {
                    progressDiv.textContent = `Imported ${data.inserted} records successfully.`;
                    progressDiv.style.color = '#10b980';
                    if (data.errors.length > 0) {
                        progressDiv.textContent += ` ${data.errors.length} errors occurred.`;
                        console.warn('Bulk upload errors:', data.errors);
                    }
                    fileInput.value = '';
                    loadDashboard();
                    showNotice(`Bulk import completed: ${data.inserted} records added`);
                } else {
                    progressDiv.textContent = 'Error: ' + (data.error || 'Upload failed');
                    progressDiv.style.color = '#f87171';
                    showError('Bulk upload failed: ' + (data.error || 'Unknown error'));
                }
            } catch (e) {
                progressDiv.textContent = 'Error: ' + e.message;
                progressDiv.style.color = '#f87171';
                showError('Upload failed: ' + e.message);
            }
        }
        document.getElementById('bulk-upload-form').addEventListener('submit', bulkUpload);
        function showNotice(msg) { const n = document.getElementById('notice'); n.style.display = 'block'; n.textContent = msg; setTimeout(() => n.style.display = 'none', 5000); }
        function showError(msg) { const e = document.getElementById('error'); e.style.display = 'block'; e.textContent = msg; }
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
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

@app.route('/add_data', methods=['POST'])
def add_data():
    data = request.get_json()
    vehicle_no = data.get('vehicle_no')
    if not vehicle_no:
        return jsonify({'error': 'vehicle_no is required'}), 400
    conn, c = get_db()
    try:
        c.execute('INSERT INTO entries (vehicle_no, entry_date, packet_count, photo_filename, driver_name, vehicle_type, route, in_time, out_time, rto, gate_pass_no, mpc_staff) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                  (vehicle_no, data.get('entry_date') or '', data.get('packet_count') or 0, None,
                   data.get('driver_name'), data.get('vehicle_type'), data.get('route'),
                   data.get('in_time'), data.get('out_time'), data.get('rto'),
                   data.get('gate_pass_no'), data.get('mpc_staff')))
        conn.commit()
    finally: conn.close()
    return jsonify({'status': 'added'})

@app.route('/bulk_upload', methods=['POST'])
def bulk_upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'error': 'Only Excel files (.xlsx, .xls) are allowed'}), 400
    
    try:
        workbook = openpyxl.load_workbook(BytesIO(file.read()))
        sheet = workbook.active
        
        # Expected columns: S. NO., VEHICLE NO., NAME OF DRIVER, VEHICLE TYPE, ROUTE, IN TIME, OUT TIME, RTO, NO. OF PKTS, GATE PASS NO., MPC STAFF
        # We'll skip the header row (row 1)
        conn, c = get_db()
        inserted = 0
        errors = []
        
        for row_idx, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not any(row):
                continue
            try:
                # Unpack row data based on Excel structure
                s_no, vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, packets, gate_pass, mpc_staff = row
                
                if not vehicle_no:
                    errors.append(f'Row {row_idx}: Missing vehicle number')
                    continue
                
                # Convert data types
                vehicle_no = str(vehicle_no).strip()
                driver_name = str(driver_name).strip() if driver_name else ''
                vehicle_type = str(vehicle_type).strip() if vehicle_type else ''
                route = str(route).strip() if route else ''
                in_time = str(in_time).strip() if in_time else ''
                out_time = str(out_time).strip() if out_time else ''
                rto = str(rto).strip() if rto else ''
                gate_pass = str(gate_pass).strip() if gate_pass else ''
                mpc_staff = str(mpc_staff).strip() if mpc_staff else ''
                
                # Handle packet count - could be int, float, or string
                try:
                    packets = int(float(packets)) if packets is not None else 0
                except (ValueError, TypeError):
                    packets = 0
                
                # Use today's date as entry_date (can be overridden if Excel has date column)
                from datetime import date
                entry_date = date.today().isoformat()
                
                c.execute('INSERT INTO entries (vehicle_no, entry_date, packet_count, photo_filename, driver_name, vehicle_type, route, in_time, out_time, rto, gate_pass_no, mpc_staff) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                          (vehicle_no, entry_date, packets, None, driver_name, vehicle_type, route, in_time, out_time, rto, gate_pass, mpc_staff))
                inserted += 1
            except Exception as e:
                errors.append(f'Row {row_idx}: {str(e)}')
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'completed',
            'inserted': inserted,
            'errors': errors
        })
    except Exception as e:
        return jsonify({'error': f'Failed to process Excel file: {str(e)}'}), 500

@app.route('/stats')
def stats():
    date_filter = request.args.get('date')
    conn, c = get_db()
    if date_filter:
        c.execute('SELECT vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, SUM(packet_count) as total_packets, gate_pass_no, mpc_staff, entry_date FROM entries WHERE entry_date = ? GROUP BY vehicle_no, entry_date', (date_filter,))
    else:
        c.execute('SELECT vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, SUM(packet_count) as total_packets, gate_pass_no, mpc_staff, entry_date FROM entries GROUP BY vehicle_no, entry_date')
    rows = c.fetchall()
    conn.close()
    return jsonify([{'vehicle_no': r[0], 'driver_name': r[1], 'vehicle_type': r[2], 'route': r[3], 'in_time': r[4], 'out_time': r[5], 'rto': r[6], 'total_packets': r[7], 'gate_pass_no': r[8], 'mpc_staff': r[9], 'date': r[10]} for r in rows])

@app.route('/search')
def search():
    vid = request.args.get('vehicle_no')
    date_filter = request.args.get('date')
    if not vid: return jsonify([])
    conn, c = get_db()
    if date_filter:
        c.execute('SELECT vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, SUM(packet_count) as total_packets, gate_pass_no, mpc_staff, entry_date FROM entries WHERE vehicle_no LIKE ? AND entry_date = ? GROUP BY vehicle_no, entry_date', ('%' + vid + '%', date_filter))
    else:
        c.execute('SELECT vehicle_no, driver_name, vehicle_type, route, in_time, out_time, rto, SUM(packet_count) as total_packets, gate_pass_no, mpc_staff, entry_date FROM entries WHERE vehicle_no LIKE ? GROUP BY vehicle_no, entry_date', ('%' + vid + '%',))
    rows = c.fetchall()
    conn.close()
    return jsonify([{'vehicle_no': r[0], 'driver_name': r[1], 'vehicle_type': r[2], 'route': r[3], 'in_time': r[4], 'out_time': r[5], 'rto': r[6], 'total_packets': r[7], 'gate_pass_no': r[8], 'mpc_staff': r[9], 'date': r[10]} for r in rows])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)