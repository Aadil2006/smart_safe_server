import os
from flask import Flask, request, jsonify, render_template_string, Response
from pymongo import MongoClient
from datetime import datetime, timedelta
import threading
import requests

app = Flask(__name__)

# ==========================================
# 1. BLYNK & DASHBOARD SETTINGS
# ==========================================
BLYNK_AUTH_TOKEN = "l3i7rUSmcoZ8n9-ZTZ9xeRNn1Pa-pgVQ"
BLYNK_URL = "https://blr1.blynk.cloud/external/api"
WEB_USER = "admin"
WEB_PASS = "12345"

# ==========================================
# 2. MONGODB DATABASE SETUP
# ==========================================
MONGO_URI = "mongodb+srv://aadilarora36_db_user:Aadil12345@cluster0.4i4g8sr.mongodb.net/?appName=Cluster0"

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client["SmartSafeDB"]
    collection = db["logs"]
    settings_collection = db["settings"]

    if settings_collection.count_documents({"type": "master_pin"}) == 0:
        settings_collection.insert_one({"type": "master_pin", "pin": "1234"})

    print("Server Started & Database Connected Successfully.")
except Exception as e:
    print("Database Connection Error:", e)

# ==========================================
# 3. ENTERPRISE ACCESS CONSOLE (HTML)
# ==========================================
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SmartSafe — Access Control Console</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {
            --bg: #09090b;
            --surface: #111113;
            --surface-2: #18181b;
            --border: #27272a;
            --border-strong: #3f3f46;
            --text: #fafafa;
            --text-muted: #a1a1aa;
            --text-dim: #71717a;
            --primary: #fafafa;
            --primary-text: #09090b;
            --success: #22c55e;
            --success-bg: rgba(34, 197, 94, 0.1);
            --danger: #ef4444;
            --danger-bg: rgba(239, 68, 68, 0.1);
            --warn: #f59e0b;
            --warn-bg: rgba(245, 158, 11, 0.1);
            --row-hover: rgba(255, 255, 255, 0.025);
        }

        body.light-mode {
            --bg: #f8fafc;
            --surface: #ffffff;
            --surface-2: #f1f5f9;
            --border: #e2e8f0;
            --border-strong: #cbd5e1;
            --text: #0f172a;
            --text-muted: #475569;
            --text-dim: #94a3b8;
            --primary: #0f172a;
            --primary-text: #ffffff;
            --success: #16a34a;
            --success-bg: rgba(22, 163, 74, 0.1);
            --danger: #dc2626;
            --danger-bg: rgba(220, 38, 38, 0.1);
            --warn: #d97706;
            --warn-bg: rgba(217, 119, 6, 0.1);
            --row-hover: #f8fafc;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; }

        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg);
            color: var(--text);
            -webkit-font-smoothing: antialiased;
            line-height: 1.5;
            min-height: 100vh;
            transition: background 0.2s ease, color 0.2s ease;
        }

        .topbar {
            border-bottom: 1px solid var(--border);
            background: var(--surface);
            position: sticky;
            top: 0;
            z-index: 20;
        }

        .topbar-inner {
            max-width: 1120px;
            margin: 0 auto;
            padding: 14px 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            flex-wrap: wrap;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .brand-mark {
            width: 34px;
            height: 34px;
            border-radius: 8px;
            background: var(--primary);
            color: var(--primary-text);
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .brand-title {
            font-size: 15px;
            font-weight: 600;
            letter-spacing: -0.02em;
        }

        .brand-sub {
            font-size: 12px;
            color: var(--text-muted);
        }

        .topbar-actions {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 6px 11px;
            border-radius: 999px;
            background: var(--surface-2);
            border: 1px solid var(--border);
            font-size: 12px;
            font-weight: 500;
            color: var(--text-muted);
        }

        .status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: var(--success);
            box-shadow: 0 0 0 3px var(--success-bg);
        }

        .btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 7px;
            padding: 8px 14px;
            font-size: 13px;
            font-weight: 500;
            font-family: inherit;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: var(--surface);
            color: var(--text);
            cursor: pointer;
            transition: all 0.15s ease;
        }

        .btn:hover {
            background: var(--surface-2);
            border-color: var(--border-strong);
        }

        .btn-primary {
            background: var(--danger);
            border-color: var(--danger);
            color: #ffffff;
        }

        .btn-primary:hover {
            background: #dc2626;
            border-color: #dc2626;
        }

        .btn-icon {
            padding: 8px;
            width: 34px;
            height: 34px;
        }

        .main {
            max-width: 1120px;
            margin: 0 auto;
            padding: 28px 24px 48px;
        }

        .overview-grid {
            display: grid;
            grid-template-columns: 1fr 280px;
            gap: 16px;
            margin-bottom: 24px;
        }

        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
        }

        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
        }

        .kpi-label {
            font-size: 12px;
            font-weight: 500;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 10px;
        }

        .kpi-value {
            font-size: 32px;
            font-weight: 600;
            letter-spacing: -0.03em;
            font-variant-numeric: tabular-nums;
        }

        .kpi-sub {
            font-size: 12px;
            color: var(--text-dim);
            margin-top: 6px;
        }

        .kpi-value.ok { color: var(--success); }
        .kpi-value.err { color: var(--danger); }

        .chart-card {
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            padding: 18px 20px;
        }

        .chart-wrap {
            height: 96px;
            position: relative;
        }

        .panel {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            overflow: hidden;
        }

        .panel-header {
            padding: 16px 20px;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        }

        .panel-title-group h2 {
            font-size: 15px;
            font-weight: 600;
            letter-spacing: -0.01em;
        }

        .panel-title-group p {
            font-size: 12px;
            color: var(--text-muted);
            margin-top: 2px;
        }

        .toolbar {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
        }

        .filter-tabs {
            display: inline-flex;
            background: var(--surface-2);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 3px;
        }

        .tab-btn {
            border: none;
            background: transparent;
            color: var(--text-muted);
            font-family: inherit;
            font-size: 12px;
            font-weight: 500;
            padding: 5px 11px;
            border-radius: 6px;
            cursor: pointer;
            transition: 0.15s;
        }

        .tab-btn.active {
            background: var(--surface);
            color: var(--text);
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2);
        }

        .search-wrap {
            position: relative;
            width: 240px;
        }

        .search-wrap svg {
            position: absolute;
            left: 11px;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-dim);
            pointer-events: none;
        }

        .search-input {
            width: 100%;
            padding: 7px 12px 7px 34px;
            font-size: 13px;
            font-family: inherit;
            border-radius: 8px;
            border: 1px solid var(--border);
            background: var(--surface-2);
            color: var(--text);
            outline: none;
            transition: border-color 0.15s;
        }

        .search-input:focus {
            border-color: var(--border-strong);
            background: var(--surface);
        }

        .table-scroll {
            overflow-x: auto;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th {
            text-align: left;
            padding: 11px 20px;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-dim);
            background: var(--surface-2);
            border-bottom: 1px solid var(--border);
        }

        td {
            padding: 13px 20px;
            font-size: 13.5px;
            border-bottom: 1px solid var(--border);
            vertical-align: middle;
        }

        tbody tr:last-child td { border-bottom: none; }
        tbody tr:hover { background: var(--row-hover); }

        .mono {
            font-family: 'JetBrains Mono', ui-monospace, monospace;
            font-size: 12.5px;
            color: var(--text-muted);
            white-space: nowrap;
        }

        .actor-cell {
            display: flex;
            align-items: center;
            gap: 10px;
            font-weight: 500;
        }

        .actor-tag {
            font-size: 11px;
            font-weight: 500;
            color: var(--text-muted);
            background: var(--surface-2);
            border: 1px solid var(--border);
            padding: 2px 7px;
            border-radius: 5px;
        }

        .badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 500;
            white-space: nowrap;
        }

        .badge::before {
            content: "";
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: currentColor;
        }

        .badge.granted { background: var(--success-bg); color: var(--success); }
        .badge.denied { background: var(--danger-bg); color: var(--danger); }
        .badge.locked { background: var(--warn-bg); color: var(--warn); }

        #listeningIndicator {
            display: none;
            font-size: 12px;
            font-weight: 500;
            color: var(--danger);
            padding: 4px 10px;
            border-radius: 6px;
            background: var(--danger-bg);
        }

        .empty-state {
            text-align: center;
            padding: 44px 20px;
            color: var(--text-dim);
            font-size: 13px;
        }

        @media (max-width: 860px) {
            .overview-grid { grid-template-columns: 1fr; }
            .kpi-grid { grid-template-columns: repeat(3, 1fr); }
        }

        @media (max-width: 600px) {
            .kpi-grid { grid-template-columns: 1fr; }
            .search-wrap { width: 100%; }
            .topbar-inner, .main { padding-left: 16px; padding-right: 16px; }
        }
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-inner">
            <div class="brand">
                <div class="brand-mark">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                </div>
                <div>
                    <div class="brand-title">SmartSafe Console</div>
                    <div class="brand-sub">IoT Vault Audit &amp; Remote Control</div>
                </div>
            </div>

            <div class="topbar-actions">
                <div class="status-pill"><span class="status-dot"></span>Server Live</div>
                <span id="listeningIndicator">Listening...</span>
                <button class="btn" onclick="startVoiceCommand()" title="Voice Command">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                    Voice
                </button>
                <button class="btn btn-primary" onclick="remoteUnlock()">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>
                    Remote Unlock
                </button>
                <button id="themeBtn" class="btn btn-icon" onclick="toggleTheme()" title="Toggle Theme">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
                </button>
            </div>
        </div>
    </header>

    <main class="main">
        <section class="overview-grid">
            <div class="kpi-grid">
                <div class="card">
                    <div class="kpi-label">Total Events</div>
                    <div class="kpi-value" id="totalLogs">0</div>
                    <div class="kpi-sub">Latest 100 audit records</div>
                </div>
                <div class="card">
                    <div class="kpi-label">Access Granted</div>
                    <div class="kpi-value ok" id="totalGranted">0</div>
                    <div class="kpi-sub">Verified unlocks</div>
                </div>
                <div class="card">
                    <div class="kpi-label">Breach Alerts</div>
                    <div class="kpi-value err" id="totalDenied">0</div>
                    <div class="kpi-sub">Denied &amp; lockout events</div>
                </div>
            </div>

            <div class="card chart-card">
                <div class="kpi-label" style="margin-bottom: 8px;">Access Ratio</div>
                <div class="chart-wrap">
                    <canvas id="securityChart"></canvas>
                </div>
            </div>
        </section>

        <section class="panel">
            <div class="panel-header">
                <div class="panel-title-group">
                    <h2>Access Audit Log</h2>
                    <p>Real-time lock, unlock, and intrusion records (IST)</p>
                </div>

                <div class="toolbar">
                    <div class="filter-tabs" role="tablist">
                        <button class="tab-btn active" onclick="setFilter('ALL', this)">All</button>
                        <button class="tab-btn" onclick="setFilter('GRANTED', this)">Granted</button>
                        <button class="tab-btn" onclick="setFilter('DENIED', this)">Alerts</button>
                        <button class="tab-btn" onclick="setFilter('LOCKED', this)">Locked</button>
                    </div>

                    <div class="search-wrap">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                        <input type="text" id="searchInput" class="search-input" placeholder="Search identity, date..." onkeyup="filterTable()">
                    </div>

                    <button class="btn" onclick="exportCSV()">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Export CSV
                    </button>
                </div>
            </div>

            <div class="table-scroll">
                <table id="logTable">
                    <thead>
                        <tr>
                            <th>Timestamp (IST)</th>
                            <th>Identity / Source</th>
                            <th>Method</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for log in logs %}
                        {% set st = log.status | upper %}
                        {% if 'GRANTED' in st or 'UNLOCKED' in st %}{% set cat = 'GRANTED' %}
                        {% elif 'DENIED' in st or 'LOCKOUT' in st %}{% set cat = 'DENIED' %}
                        {% else %}{% set cat = 'LOCKED' %}{% endif %}
                        <tr data-category="{{ cat }}">
                            <td class="mono">{{ log.time_str }}</td>
                            <td>
                                <div class="actor-cell">
                                    <span>{{ log.rfid_tag }}</span>
                                </div>
                            </td>
                            <td>
                                {% if 'PIN' in log.rfid_tag %}<span class="actor-tag">Keypad</span>
                                {% elif 'App' in log.rfid_tag %}<span class="actor-tag">Remote</span>
                                {% elif 'SYSTEM' in log.rfid_tag %}<span class="actor-tag">System</span>
                                {% else %}<span class="actor-tag">RFID</span>{% endif %}
                            </td>
                            <td>
                                {% if cat == 'GRANTED' %}<span class="badge granted">{{ log.status }}</span>
                                {% elif cat == 'DENIED' %}<span class="badge denied">{{ log.status }}</span>
                                {% else %}<span class="badge locked">{{ log.status }}</span>{% endif %}
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="4" id="noRecords" class="empty-state">No access records logged yet.</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </section>
    </main>

    <script>
        let activeFilter = 'ALL';
        let myChart;

        const sunIcon = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
        const moonIcon = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';

        function toggleTheme() {
            document.body.classList.toggle('light-mode');
            const isLight = document.body.classList.contains('light-mode');
            document.getElementById('themeBtn').innerHTML = isLight ? moonIcon : sunIcon;
            localStorage.setItem('theme', isLight ? 'light' : 'dark');
            updateChartTheme();
        }

        function updateChartTheme() {
            if (myChart) {
                myChart.options.plugins.legend.labels.color = document.body.classList.contains('light-mode') ? '#475569' : '#a1a1aa';
                myChart.update();
            }
        }

        if (localStorage.getItem('theme') === 'light') toggleTheme();

        function updateStats() {
            try {
                const rows = document.querySelectorAll("#logTable tbody tr");
                let total = 0, granted = 0, denied = 0;

                rows.forEach(row => {
                    if (row.style.display !== "none" && !row.querySelector("#noRecords")) {
                        total++;
                        const cat = row.getAttribute("data-category");
                        if (cat === "GRANTED") granted++;
                        if (cat === "DENIED") denied++;
                    }
                });

                document.getElementById("totalLogs").innerText = total;
                document.getElementById("totalGranted").innerText = granted;
                document.getElementById("totalDenied").innerText = denied;
                updateChartData(granted, denied);
            } catch (e) { console.error("Stats Error:", e); }
        }

        function initChart() {
            const ctx = document.getElementById('securityChart').getContext('2d');
            myChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['Granted', 'Alerts'],
                    datasets: [{
                        data: [0, 0],
                        backgroundColor: ['#22c55e', '#ef4444'],
                        borderWidth: 0,
                        hoverOffset: 3
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: '74%',
                    plugins: {
                        legend: {
                            position: 'right',
                            labels: {
                                boxWidth: 10,
                                boxHeight: 10,
                                usePointStyle: true,
                                pointStyle: 'circle',
                                color: document.body.classList.contains('light-mode') ? '#475569' : '#a1a1aa',
                                font: { family: 'Inter', size: 12 }
                            }
                        }
                    }
                }
            });
        }

        function updateChartData(granted, denied) {
            if (!myChart) return;
            if (granted === 0 && denied === 0) {
                myChart.data.datasets[0].data = [1];
                myChart.data.datasets[0].backgroundColor = ['#3f3f46'];
                myChart.data.labels = ['No Data'];
            } else {
                myChart.data.datasets[0].data = [granted, denied];
                myChart.data.datasets[0].backgroundColor = ['#22c55e', '#ef4444'];
                myChart.data.labels = ['Granted', 'Alerts'];
            }
            myChart.update();
        }

        window.onload = function () {
            updateStats();
            try {
                if (typeof Chart !== 'undefined') {
                    initChart();
                    updateStats();
                    updateChartTheme();
                }
            } catch (e) { console.error("Chart load failed", e); }
        };

        function setFilter(category, btn) {
            activeFilter = category;
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            filterTable();
        }

        function filterTable() {
            const filter = document.getElementById("searchInput").value.toUpperCase();
            const rows = document.querySelectorAll("#logTable tbody tr");
            rows.forEach(row => {
                if (row.querySelector("#noRecords")) return;
                const cat = row.getAttribute("data-category");
                const txt = (row.textContent || row.innerText).toUpperCase();
                const matchesCat = (activeFilter === 'ALL' || cat === activeFilter);
                const matchesTxt = txt.indexOf(filter) > -1;
                row.style.display = (matchesCat && matchesTxt) ? "" : "none";
            });
            updateStats();
        }

        function remoteUnlock() {
            if (confirm("Confirm remote unlock? This will immediately open the safe lock.")) {
                const speech = new SpeechSynthesisUtterance("Command received. Unlocking safe.");
                window.speechSynthesis.speak(speech);

                fetch('/web_unlock', { method: 'POST' })
                    .then(response => response.json())
                    .then(() => { setTimeout(() => location.reload(), 2000); });
            }
        }

        function startVoiceCommand() {
            if (!('webkitSpeechRecognition' in window)) {
                alert("Voice recognition requires Google Chrome.");
                return;
            }

            const recognition = new webkitSpeechRecognition();
            recognition.lang = "en-US";
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            const indicator = document.getElementById('listeningIndicator');

            recognition.onstart = function () {
                if (indicator) indicator.style.display = "inline-block";
                window.speechSynthesis.speak(new SpeechSynthesisUtterance("Waiting for command."));
            };

            recognition.onresult = function (event) {
                const command = event.results[0][0].transcript.toLowerCase();
                if (indicator) indicator.style.display = "none";

                if (command.includes("unlock") || command.includes("open")) {
                    remoteUnlock();
                } else {
                    window.speechSynthesis.speak(new SpeechSynthesisUtterance("Command not recognized."));
                    alert("Heard: '" + command + "'. Say 'unlock' or 'open'.");
                }
            };

            recognition.onerror = function () {
                if (indicator) indicator.style.display = "none";
            };

            recognition.start();
        }

        function exportCSV() {
            const rows = document.querySelectorAll("#logTable tr");
            const csv = [];
            rows.forEach(r => {
                if (r.style.display !== "none" && !r.querySelector("#noRecords")) {
                    const row = [];
                    r.querySelectorAll("td, th").forEach(col => {
                        row.push('"' + col.innerText.replace(/"/g, '""').trim() + '"');
                    });
                    csv.push(row.join(","));
                }
            });
            const link = document.createElement("a");
            link.download = "SmartSafe_Security_Report.csv";
            link.href = window.URL.createObjectURL(new Blob([csv.join("\\n")], { type: "text/csv" }));
            link.click();
        }

        setInterval(() => {
            if (!document.getElementById("searchInput").value && activeFilter === 'ALL') location.reload();
        }, 30000);
    </script>
</body>
</html>
"""

# ==========================================
# EMAIL SENDING API (GOOGLE APPS SCRIPT)
# ==========================================
GOOGLE_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbzyrcRKzeJ_RbCNPiPpu9EM_uMgsjue1kUhru1UnezR_NLw0isrWO6ngMwt7nR5h5lR/exec"
EMAIL_ID = "aadilarora36@gmail.com"

def send_email_sync(subject, body):
    try:
        payload = {"subject": subject, "body": body, "email": EMAIL_ID}
        headers = {"Content-Type": "application/json"}
        response = requests.post(GOOGLE_SCRIPT_URL, json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            return True, "Email sent successfully!"
        return False, f"HTTP Error: {response.text}"
    except Exception as e:
        return False, str(e)

def send_email_async(subject, body):
    send_email_sync(subject, body)

@app.route('/send_email', methods=['POST'])
def send_email():
    try:
        data = request.get_json()
        subject = data.get("subject", "Smart Safe Alert")
        body = data.get("body", "")
        threading.Thread(target=send_email_async, args=(subject, body)).start()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/test_email', methods=['GET'])
def test_email():
    success, msg = send_email_sync("Smart Safe Setup", "Test email successful.")
    if success:
        return f"<h1>EMAIL SENT</h1><p>Check {EMAIL_ID} Inbox.</p>"
    return f"<h1>FAILED</h1><pre style='color:red;'>{msg}</pre>"

# ==========================================
# 4. API FOR ESP32 & BLYNK
# ==========================================
@app.route('/log', methods=['POST'])
def log_access():
    try:
        data = request.get_json()
        tag = data.get("rfid_tag", "Unknown")
        status = data.get("status", "Unknown")
        log_entry = {"rfid_tag": tag, "status": status, "timestamp": datetime.now()}
        collection.insert_one(log_entry)

        if status == "Lockout":
            alert_msg = "SECURITY: 30s Lockout Active!"
        elif status == "Locked":
            alert_msg = "Safe is now Locked"
        elif "Denied" in status:
            alert_msg = f"Intruder: {tag} Denied!"
        else:
            alert_msg = f"Unlocked by {tag}"

        try:
            requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v2={alert_msg}", timeout=5)
        except:
            pass
        return jsonify({"message": "Log saved"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def clear_otp():
    try:
        requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v1=---", timeout=5)
    except:
        pass

@app.route('/send_otp', methods=['POST'])
def send_otp():
    try:
        data = request.get_json()
        otp = data.get('otp', '0000')
        requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v1=OTP: {otp}", timeout=5)
        threading.Timer(60.0, clear_otp).start()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/blynk_sync', methods=['GET', 'POST'])
def blynk_sync():
    try:
        if request.method == 'POST':
            state = request.get_json().get("state", "0")
            requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v4={state}", timeout=5)
            return jsonify({"success": True})
        res = requests.get(f"{BLYNK_URL}/get?token={BLYNK_AUTH_TOKEN}&v4", timeout=5)
        if res.status_code == 200 and "1" in res.text:
            return "1"
        elif res.status_code == 200 and "0" in res.text:
            return "0"
        return "ERROR"
    except:
        return "ERROR"

@app.route('/get_pin', methods=['GET'])
def get_pin():
    try:
        doc = settings_collection.find_one({"type": "master_pin"})
        return jsonify({"pin": str(doc["pin"])}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/update_pin', methods=['POST'])
def update_pin():
    try:
        new_pin = request.get_json().get("new_pin")
        settings_collection.update_one({"type": "master_pin"}, {"$set": {"pin": str(new_pin)}})
        return jsonify({"message": "PIN updated"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/')
def index():
    auth = request.authorization
    if not auth or not (auth.username == WEB_USER and auth.password == WEB_PASS):
        return Response('Security Alert: Login Required.', 401, {'WWW-Authenticate': 'Basic realm="Login Required"'})
    logs_cursor = collection.find().sort("timestamp", -1).limit(100)
    logs_list = []
    for log in logs_cursor:
        ts = log.get('timestamp')
        if isinstance(ts, datetime):
            ist_ts = ts + timedelta(hours=5, minutes=30)
            time_str = ist_ts.strftime("%d %b %Y, %I:%M:%S %p")
        else:
            time_str = "Unknown"
        logs_list.append({
            "time_str": time_str,
            "rfid_tag": log.get('rfid_tag', ''),
            "status": log.get('status', '')
        })
    return render_template_string(DASHBOARD_HTML, logs=logs_list)

@app.route('/web_unlock', methods=['POST'])
def web_unlock():
    requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v4=1", timeout=5)
    return jsonify({"success": True})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
