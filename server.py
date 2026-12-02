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
last_heartbeat_db_write = datetime.min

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

def record_heartbeat(force=False):
    global last_heartbeat_db_write
    now = datetime.now()
    if force or (now - last_heartbeat_db_write).total_seconds() >= 4:
        last_heartbeat_db_write = now
        try:
            settings_collection.update_one(
                {"type": "heartbeat"},
                {"$set": {"last_seen": now}},
                upsert=True
            )
        except:
            pass

def is_device_online():
    try:
        doc = settings_collection.find_one({"type": "heartbeat"})
        if doc and isinstance(doc.get("last_seen"), datetime):
            return (datetime.now() - doc["last_seen"]).total_seconds() <= 15
    except:
        pass
    return False

# ==========================================
# 3. SMART SAFE ACCESS CONSOLE (HTML)
# ==========================================
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>SmartSafe — Access Control Console</title>
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
    <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2309090b'/%3E%3Cpath d='M32 10L14 18v14c0 12.2 7.7 23.4 18 27 10.3-3.6 18-14.8 18-27V18L32 10z' fill='none' stroke='%2322c55e' stroke-width='4' stroke-linejoin='round'/%3E%3Ccircle cx='32' cy='31' r='6' fill='none' stroke='%23fafafa' stroke-width='3.5'/%3E%3Cpath d='M32 37v6' stroke='%23fafafa' stroke-width='3.5' stroke-linecap='round'/%3E%3C/svg%3E">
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
            --success: #22c55e;
            --success-bg: rgba(34, 197, 94, 0.12);
            --danger: #ef4444;
            --danger-bg: rgba(239, 68, 68, 0.12);
            --warn: #f59e0b;
            --warn-bg: rgba(245, 158, 11, 0.12);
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
            --success: #16a34a;
            --success-bg: rgba(22, 163, 74, 0.1);
            --danger: #dc2626;
            --danger-bg: rgba(220, 38, 38, 0.1);
            --warn: #d97706;
            --warn-bg: rgba(217, 119, 6, 0.1);
            --row-hover: #f8fafc;
        }

        * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }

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
            gap: 12px;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-right: auto;
        }

        .brand-mark {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #18181b 0%, #27272a 100%);
            border: 1px solid var(--border-strong);
            color: #22c55e;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(0,0,0,0.25);
        }

        body.light-mode .brand-mark {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            border-color: #334155;
        }

        .brand-title {
            font-size: 15.5px;
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.2;
        }

        .brand-sub {
            font-size: 12px;
            color: var(--text-muted);
        }

        .topbar-meta {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .topbar-actions {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .status-pill {
            display: inline-flex;
            align-items: center;
            gap: 7px;
            padding: 6px 12px;
            border-radius: 999px;
            background: var(--surface-2);
            border: 1px solid var(--border);
            font-size: 12.5px;
            font-weight: 600;
            color: var(--text);
            white-space: nowrap;
            transition: all 0.2s ease;
        }

        .status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: var(--danger);
            flex-shrink: 0;
        }

        .status-pill.online {
            border-color: rgba(34, 197, 94, 0.35);
            color: var(--success);
        }

        .status-pill.online .status-dot {
            background: var(--success);
            box-shadow: 0 0 0 3px var(--success-bg);
            animation: pulseDot 2s infinite;
        }

        .status-pill.offline {
            border-color: rgba(239, 68, 68, 0.35);
            color: var(--danger);
        }

        .status-pill.offline .status-dot {
            background: var(--danger);
            box-shadow: 0 0 0 3px var(--danger-bg);
        }

        @keyframes pulseDot {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.55; transform: scale(0.85); }
        }

        .btn {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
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
            white-space: nowrap;
        }

        .btn:hover {
            background: var(--surface-2);
            border-color: var(--border-strong);
        }

        .btn:active {
            transform: scale(0.98);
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

        .btn-voice-active {
            border-color: var(--danger);
            background: var(--danger-bg);
            color: var(--danger);
        }

        .main {
            max-width: 1120px;
            margin: 0 auto;
            padding: 28px 24px 56px;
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
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 10px;
            white-space: nowrap;
        }

        .kpi-value {
            font-size: 32px;
            font-weight: 600;
            letter-spacing: -0.03em;
            font-variant-numeric: tabular-nums;
            line-height: 1.1;
        }

        .kpi-sub {
            font-size: 12px;
            color: var(--text-dim);
            margin-top: 8px;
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

        /* FIXED 2-ROW HEADER: ZERO SHIFTING ON TAB SWITCH */
        .panel-header {
            padding: 18px 20px;
            border-bottom: 1px solid var(--border);
            display: flex;
            flex-direction: column;
            align-items: stretch;
            gap: 14px;
        }

        .panel-title-group h2 {
            font-size: 15.5px;
            font-weight: 600;
            letter-spacing: -0.01em;
        }

        .panel-title-group p {
            font-size: 12.5px;
            color: var(--text-muted);
            margin-top: 2px;
        }

        .toolbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            flex-wrap: wrap;
        }

        .toolbar-right {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .filter-tabs {
            display: inline-flex;
            background: var(--surface-2);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 3px;
            gap: 2px;
            flex-shrink: 0;
        }

        .tab-btn {
            border: none;
            background: transparent;
            color: var(--text-muted);
            font-family: inherit;
            font-size: 12.5px;
            font-weight: 600;
            padding: 6px 12px;
            border-radius: 6px;
            cursor: pointer;
            transition: background 0.15s, color 0.15s;
            white-space: nowrap;
        }

        .tab-btn:hover { color: var(--text); }

        .tab-btn.active {
            background: var(--surface);
            color: var(--text);
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.2);
        }

        .search-wrap {
            position: relative;
            width: 240px;
        }

        .search-input {
            width: 100%;
            padding: 7px 12px;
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

        .table-scroll { overflow-x: auto; }

        table { width: 100%; border-collapse: collapse; }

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
            gap: 8px;
            font-weight: 500;
        }

        .actor-tag {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            font-size: 12px;
            font-weight: 500;
            color: var(--text-muted);
            background: var(--surface-2);
            border: 1px solid var(--border);
            padding: 3px 9px;
            border-radius: 6px;
            white-space: nowrap;
        }

        .badge {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 4px 10px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 600;
            white-space: nowrap;
        }

        .badge.granted { background: var(--success-bg); color: var(--success); }
        .badge.denied { background: var(--danger-bg); color: var(--danger); }
        .badge.locked { background: var(--warn-bg); color: var(--warn); }

        .empty-state {
            text-align: center;
            padding: 44px 20px;
            color: var(--text-dim);
            font-size: 13.5px;
        }

        #toast {
            position: fixed;
            bottom: 24px;
            right: 24px;
            background: var(--surface);
            color: var(--text);
            border: 1px solid var(--border-strong);
            padding: 12px 18px;
            border-radius: 10px;
            font-size: 13.5px;
            font-weight: 500;
            box-shadow: 0 10px 30px rgba(0,0,0,0.35);
            display: none;
            z-index: 100;
            max-width: 360px;
        }

        @media (max-width: 860px) {
            .overview-grid { grid-template-columns: 1fr; }
        }

        /* ==========================================
           MOBILE-FIRST APP EXPERIENCE (<= 640px)
        ========================================== */
        @media (max-width: 640px) {
            .topbar-inner {
                padding: 12px 14px;
                flex-wrap: wrap;
                gap: 10px;
            }

            .brand {
                gap: 9px;
            }

            .brand-mark {
                width: 34px;
                height: 34px;
                border-radius: 9px;
            }

            .brand-title {
                font-size: 14.5px;
            }

            .brand-sub {
                display: none;
            }

            .topbar-meta {
                gap: 6px;
            }

            .status-pill {
                padding: 5px 10px;
                font-size: 11.5px;
            }

            #themeBtn {
                padding: 6px 10px;
                font-size: 12px;
            }

            .topbar-actions {
                width: 100%;
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 8px;
            }

            .topbar-actions .btn {
                width: 100%;
                padding: 10px 10px;
                font-size: 13px;
                border-radius: 9px;
            }

            .main {
                padding: 14px 14px 40px;
            }

            .overview-grid {
                gap: 10px;
                margin-bottom: 14px;
            }

            /* 3 compact KPI cards in one horizontal row */
            .kpi-grid {
                grid-template-columns: repeat(3, 1fr);
                gap: 8px;
            }

            .kpi-grid .card {
                padding: 12px 10px;
                border-radius: 10px;
                text-align: center;
            }

            .kpi-label {
                font-size: 10.5px;
                margin-bottom: 6px;
                letter-spacing: 0.02em;
            }

            .kpi-value {
                font-size: 24px;
            }

            .kpi-sub {
                display: none;
            }

            .chart-card {
                padding: 12px 14px;
                border-radius: 10px;
            }

            .chart-wrap {
                height: 82px;
            }

            /* Convert panel + table into sleek native cards */
            .panel {
                background: transparent;
                border: none;
                border-radius: 0;
                overflow: visible;
            }

            .panel-header {
                background: var(--surface);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 14px;
                gap: 12px;
                margin-bottom: 10px;
            }

            .panel-title-group h2 {
                font-size: 14.5px;
            }

            .panel-title-group p {
                font-size: 11.5px;
            }

            .toolbar {
                gap: 10px;
            }

            .filter-tabs {
                width: 100%;
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                padding: 3px;
            }

            .tab-btn {
                padding: 7px 4px;
                font-size: 11.5px;
                text-align: center;
            }

            .toolbar-right {
                width: 100%;
                display: flex;
                flex-wrap: nowrap;
                gap: 8px;
            }

            .search-wrap {
                flex: 1;
                width: auto;
                min-width: 0;
            }

            .search-input {
                font-size: 14px;
                padding: 8px 11px;
            }

            .export-btn {
                padding: 8px 11px;
                font-size: 12px;
                flex-shrink: 0;
            }

            /* Zero horizontal scroll: Card-style rows */
            .table-scroll {
                overflow-x: visible;
            }

            #logTable, #logTable tbody {
                display: block;
                width: 100%;
            }

            #logTable thead {
                display: none;
            }

            #logTable tbody tr[data-category] {
                display: grid;
                grid-template-columns: minmax(0, 1fr) auto;
                grid-template-areas:
                    "actor status"
                    "time method";
                align-items: center;
                gap: 8px 10px;
                background: var(--surface);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 13px 14px;
                margin-bottom: 8px;
            }

            #logTable tbody tr[data-category] td {
                display: block;
                padding: 0;
                border: none;
            }

            #logTable tbody tr[data-category] td:nth-child(1) {
                grid-area: time;
                font-size: 11.5px;
                color: var(--text-dim);
            }

            #logTable tbody tr[data-category] td:nth-child(2) {
                grid-area: actor;
                font-size: 14px;
                font-weight: 600;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            #logTable tbody tr[data-category] td:nth-child(3) {
                grid-area: method;
                justify-self: end;
            }

            #logTable tbody tr[data-category] td:nth-child(4) {
                grid-area: status;
                justify-self: end;
            }

            .actor-tag {
                font-size: 11px;
                padding: 2px 7px;
            }

            .badge {
                font-size: 11px;
                padding: 3px 8px;
            }

            #logTable tbody tr#emptyRow {
                display: block;
                background: var(--surface);
                border: 1px solid var(--border);
                border-radius: 12px;
            }

            #logTable tbody tr#emptyRow td {
                display: block;
                border: none;
            }

            #toast {
                left: 14px;
                right: 14px;
                bottom: 16px;
                max-width: none;
                text-align: center;
            }
        }
    </style>
</head>
<body>
    <header class="topbar">
        <div class="topbar-inner">
            <div class="brand">
                <div class="brand-mark">
                    <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M12 2L4 5.5v6.5c0 5.3 3.4 10.1 8 11.8 4.6-1.7 8-6.5 8-11.8V5.5L12 2z"/>
                        <circle cx="12" cy="11.5" r="2.5" stroke="#fafafa"/>
                        <path d="M12 14v2.5" stroke="#fafafa"/>
                    </svg>
                </div>
                <div>
                    <div class="brand-title">SmartSafe Console</div>
                    <div class="brand-sub">IoT Vault Audit &amp; Remote Control</div>
                </div>
            </div>

            <div class="topbar-meta">
                <div id="deviceStatusPill" class="status-pill {{ 'online' if device_online else 'offline' }}">
                    <span class="status-dot"></span>
                    <span id="deviceStatusText">{{ 'Safe Online' if device_online else 'Safe Offline' }}</span>
                </div>
                <button id="themeBtn" class="btn" onclick="toggleTheme()" title="Toggle Theme">☀️ Light</button>
            </div>

            <div class="topbar-actions">
                <button id="voiceBtn" class="btn" onclick="toggleVoiceCommand()" title="Say 'Unlock' or 'Open'">🎤 Voice AI</button>
                <button class="btn btn-primary" onclick="remoteUnlock(false)">🔓 Remote Unlock</button>
            </div>
        </div>
    </header>

    <main class="main">
        <section class="overview-grid">
            <div class="kpi-grid">
                <div class="card">
                    <div class="kpi-label">📊 Total</div>
                    <div class="kpi-value" id="totalLogs">0</div>
                    <div class="kpi-sub">Latest 100 audit records</div>
                </div>
                <div class="card">
                    <div class="kpi-label">✅ Granted</div>
                    <div class="kpi-value ok" id="totalGranted">0</div>
                    <div class="kpi-sub">Verified unlocks</div>
                </div>
                <div class="card">
                    <div class="kpi-label">🚨 Alerts</div>
                    <div class="kpi-value err" id="totalDenied">0</div>
                    <div class="kpi-sub">Denied &amp; lockout events</div>
                </div>
            </div>

            <div class="card chart-card">
                <div class="kpi-label" style="margin-bottom: 8px;">📈 Access Ratio</div>
                <div class="chart-wrap">
                    <canvas id="securityChart"></canvas>
                </div>
            </div>
        </section>

        <section class="panel">
            <div class="panel-header">
                <div class="panel-title-group">
                    <h2 id="tableHeading">📋 Access Activity</h2>
                    <p id="tableSub">Showing all unlocks and denied attempts together (IST)</p>
                </div>

                <div class="toolbar">
                    <div class="filter-tabs" role="tablist">
                        <button class="tab-btn active" data-tab="MAIN" onclick="setFilter('MAIN', this)">📋 All</button>
                        <button class="tab-btn" data-tab="GRANTED" onclick="setFilter('GRANTED', this)">🔓 Unlocks</button>
                        <button class="tab-btn" data-tab="DENIED" onclick="setFilter('DENIED', this)">🚨 Denied</button>
                        <button class="tab-btn" data-tab="LOCKED" onclick="setFilter('LOCKED', this)">🔒 Locks</button>
                    </div>

                    <div class="toolbar-right">
                        <div class="search-wrap">
                            <input type="text" id="searchInput" class="search-input" placeholder="🔍 Search user, date, method..." onkeyup="filterTable()">
                        </div>
                        <button class="btn export-btn" onclick="exportCSV()">📥 CSV</button>
                    </div>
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
                                    {% if 'Aadil' in log.rfid_tag %}<span>🧑‍💻</span>
                                    {% elif 'Family' in log.rfid_tag %}<span>👨‍👩‍👦</span>
                                    {% elif 'Web' in log.rfid_tag %}<span>🌐</span>
                                    {% elif 'Blynk' in log.rfid_tag or 'App' in log.rfid_tag %}<span>📱</span>
                                    {% elif 'PIN' in log.rfid_tag or 'Keypad' in log.rfid_tag %}<span>🔢</span>
                                    {% elif 'SYSTEM' in log.rfid_tag %}<span>⚙️</span>
                                    {% else %}<span>⚠️</span>{% endif %}
                                    <span>{{ log.rfid_tag }}</span>
                                </div>
                            </td>
                            <td>
                                {% if 'Web' in log.rfid_tag %}<span class="actor-tag">🌐 Web Portal</span>
                                {% elif 'Blynk' in log.rfid_tag or 'App' in log.rfid_tag %}<span class="actor-tag">📱 Blynk App</span>
                                {% elif 'PIN' in log.rfid_tag or 'Keypad' in log.rfid_tag %}<span class="actor-tag">🔢 Keypad</span>
                                {% elif 'SYSTEM' in log.rfid_tag %}<span class="actor-tag">⚙️ System</span>
                                {% else %}<span class="actor-tag">💳 RFID Card</span>{% endif %}
                            </td>
                            <td>
                                {% if cat == 'GRANTED' %}<span class="badge granted">✅ {{ log.status }}</span>
                                {% elif cat == 'DENIED' %}<span class="badge denied">🚨 {{ log.status }}</span>
                                {% else %}<span class="badge locked">🔒 {{ log.status }}</span>{% endif %}
                            </td>
                        </tr>
                        {% endfor %}
                        <tr id="emptyRow" style="display:none;">
                            <td colspan="4" class="empty-state">No records found in this view.</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>
    </main>

    <div id="toast"></div>

    <script>
        let activeFilter = sessionStorage.getItem('smartSafeTab_v2') || 'MAIN';
        let myChart;
        let recognition = null;
        let isListening = false;
        let toastTimer = null;
        let deviceIsOnline = {{ 'true' if device_online else 'false' }};

        const tabMeta = {
            'MAIN':    ['📋 Access Activity', 'Showing all unlocks and denied attempts together (IST)'],
            'GRANTED': ['🔓 Unlock History', 'Showing verified unlocks and entry methods (IST)'],
            'DENIED':  ['🚨 Denied & Breach Alerts', 'Unauthorized attempts and lockout triggers (IST)'],
            'LOCKED':  ['🔒 Lock History', 'Showing when the safe was locked and by which method (IST)']
        };

        function showToast(msg, duration = 3500) {
            const el = document.getElementById('toast');
            el.innerText = msg;
            el.style.display = 'block';
            clearTimeout(toastTimer);
            if (duration > 0) {
                toastTimer = setTimeout(() => { el.style.display = 'none'; }, duration);
            }
        }

        function updateThemeBtnLabel() {
            const isLight = document.body.classList.contains('light-mode');
            const isMobile = window.innerWidth <= 640;
            document.getElementById('themeBtn').innerText = isLight
                ? (isMobile ? '🌙' : '🌙 Dark')
                : (isMobile ? '☀️' : '☀️ Light');
        }

        function toggleTheme() {
            document.body.classList.toggle('light-mode');
            const isLight = document.body.classList.contains('light-mode');
            localStorage.setItem('theme', isLight ? 'light' : 'dark');
            updateThemeBtnLabel();
            updateChartTheme();
        }

        function updateChartTheme() {
            if (myChart) {
                myChart.options.plugins.legend.labels.color = document.body.classList.contains('light-mode') ? '#475569' : '#a1a1aa';
                myChart.update();
            }
        }

        if (localStorage.getItem('theme') === 'light') document.body.classList.add('light-mode');
        updateThemeBtnLabel();
        window.addEventListener('resize', updateThemeBtnLabel);

        function computeGlobalStats() {
            const rows = document.querySelectorAll("#logTable tbody tr[data-category]");
            let total = 0, granted = 0, denied = 0;

            rows.forEach(row => {
                total++;
                const cat = row.getAttribute("data-category");
                if (cat === "GRANTED") granted++;
                if (cat === "DENIED") denied++;
            });

            document.getElementById("totalLogs").innerText = total;
            document.getElementById("totalGranted").innerText = granted;
            document.getElementById("totalDenied").innerText = denied;
            updateChartData(granted, denied);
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

        function setFilter(category, btn) {
            activeFilter = category;
            sessionStorage.setItem('smartSafeTab_v2', category);
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            if (btn) btn.classList.add('active');
            document.getElementById('tableHeading').innerText = tabMeta[category][0];
            document.getElementById('tableSub').innerText = tabMeta[category][1];
            filterTable();
        }

        function filterTable() {
            const filter = document.getElementById("searchInput").value.toUpperCase();
            const rows = document.querySelectorAll("#logTable tbody tr[data-category]");
            let visibleCount = 0;

            rows.forEach(row => {
                const cat = row.getAttribute("data-category");
                const txt = (row.textContent || row.innerText).toUpperCase();
                const matchesCat = (activeFilter === 'MAIN')
                    ? (cat === 'GRANTED' || cat === 'DENIED')
                    : (cat === activeFilter);
                const matchesTxt = txt.indexOf(filter) > -1;
                const show = matchesCat && matchesTxt;
                row.style.display = show ? "" : "none";
                if (show) visibleCount++;
            });

            document.getElementById('emptyRow').style.display = visibleCount === 0 ? "" : "none";
        }

        function pollDeviceStatus() {
            fetch('/device_status')
                .then(r => r.json())
                .then(data => {
                    deviceIsOnline = !!data.online;
                    const pill = document.getElementById('deviceStatusPill');
                    const txt = document.getElementById('deviceStatusText');
                    pill.classList.toggle('online', deviceIsOnline);
                    pill.classList.toggle('offline', !deviceIsOnline);
                    txt.innerText = deviceIsOnline ? 'Safe Online' : 'Safe Offline';
                })
                .catch(() => {});
        }

        function remoteUnlock(fromVoice = false) {
            if (!fromVoice) {
                const msg = deviceIsOnline
                    ? "🔓 Confirm Remote Unlock? Safe will open immediately."
                    : "⚠️ Safe appears OFFLINE right now. Still send unlock command?";
                if (!confirm(msg)) return;
            }

            showToast(deviceIsOnline
                ? "🔓 Unlock command sent to SmartSafe..."
                : "⚠️ Safe is offline — command queued on server.", 3000);

            try {
                window.speechSynthesis.cancel();
                window.speechSynthesis.speak(new SpeechSynthesisUtterance("Unlocking safe."));
            } catch (e) {}

            fetch('/web_unlock', { method: 'POST' })
                .then(response => response.json())
                .then(() => { setTimeout(() => location.reload(), 2500); })
                .catch(() => showToast("❌ Failed to reach server."));
        }

        function stopVoiceUI() {
            isListening = false;
            const btn = document.getElementById('voiceBtn');
            btn.classList.remove('btn-voice-active');
            btn.innerText = '🎤 Voice AI';
        }

        function toggleVoiceCommand() {
            const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRec) {
                showToast("❌ Voice AI sirf Google Chrome / Edge mein chalta hai.");
                return;
            }

            if (isListening && recognition) {
                recognition.stop();
                stopVoiceUI();
                showToast("🎤 Voice AI stopped.");
                return;
            }

            window.speechSynthesis.cancel();
            recognition = new SpeechRec();
            recognition.lang = "en-IN";
            recognition.continuous = false;
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            recognition.onstart = function () {
                isListening = true;
                const btn = document.getElementById('voiceBtn');
                btn.classList.add('btn-voice-active');
                btn.innerText = '🔴 Listening...';
                showToast("🎤 Speak now: say 'Unlock', 'Open', or 'Kholo'", 0);
            };

            recognition.onresult = function (event) {
                const command = event.results[0][0].transcript.toLowerCase().trim();
                recognition.stop();
                stopVoiceUI();

                if (command.includes("unlock") || command.includes("open") || command.includes("kholo") || command.includes("khul")) {
                    showToast(`✅ Heard "${command}" — Unlocking Safe...`, 3000);
                    remoteUnlock(true);
                } else {
                    showToast(`❓ Heard "${command}" — Say "Unlock" or "Open".`, 4000);
                }
            };

            recognition.onerror = function (event) {
                stopVoiceUI();
                if (event.error === 'no-speech') {
                    showToast("🎤 Koi awaaz nahi aayi. Dobara try kar.");
                } else if (event.error === 'not-allowed') {
                    showToast("❌ Browser mein Microphone permission allow kar.");
                } else {
                    showToast("❌ Voice error: " + event.error);
                }
            };

            recognition.onend = function () {
                stopVoiceUI();
            };

            recognition.start();
        }

        function exportCSV() {
            const rows = document.querySelectorAll("#logTable tr");
            const csv = [];
            rows.forEach(r => {
                if (r.style.display !== "none" && r.id !== "emptyRow") {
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

        window.onload = function () {
            try {
                if (typeof Chart !== 'undefined') {
                    initChart();
                    updateChartTheme();
                }
            } catch (e) { console.error("Chart load failed", e); }

            computeGlobalStats();
            const initialBtn = document.querySelector(`.tab-btn[data-tab="${activeFilter}"]`) || document.querySelector('.tab-btn[data-tab="MAIN"]');
            setFilter(activeFilter, initialBtn);

            setInterval(pollDeviceStatus, 5000);
            setInterval(() => {
                if (!document.getElementById("searchInput").value && !isListening) {
                    location.reload();
                }
            }, 30000);
        };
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
        record_heartbeat(force=True)
        data = request.get_json()
        tag = data.get("rfid_tag", "Unknown")
        status = data.get("status", "Unknown")
        log_entry = {"rfid_tag": tag, "status": status, "timestamp": datetime.now()}
        collection.insert_one(log_entry)

        if tag == "Web Portal" or status == "Locked":
            settings_collection.update_one(
                {"type": "unlock_source"},
                {"$set": {"source": "BLYNK", "ts": datetime.now()}},
                upsert=True
            )

        if status == "Lockout":
            alert_msg = "🚨 SECURITY: 30s Lockout Active!"
        elif status == "Locked":
            alert_msg = f"🔒 Locked by {tag}"
        elif "Denied" in status:
            alert_msg = f"🚫 Intruder: {tag} Denied!"
        else:
            alert_msg = f"✅ Unlocked by {tag}"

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
        record_heartbeat()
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
        record_heartbeat()
        if request.method == 'POST':
            state = request.get_json().get("state", "0")
            if state == "0":
                settings_collection.update_one(
                    {"type": "unlock_source"},
                    {"$set": {"source": "BLYNK", "ts": datetime.now()}},
                    upsert=True
                )
            requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v4={state}", timeout=5)
            return jsonify({"success": True})

        res = requests.get(f"{BLYNK_URL}/get?token={BLYNK_AUTH_TOKEN}&v4", timeout=5)
        if res.status_code == 200 and "1" in res.text:
            src_doc = settings_collection.find_one({"type": "unlock_source"})
            if (
                src_doc
                and src_doc.get("source") == "WEB"
                and isinstance(src_doc.get("ts"), datetime)
                and (datetime.now() - src_doc["ts"]).total_seconds() <= 30
            ):
                return "WEB"
            return "1"
        elif res.status_code == 200 and "0" in res.text:
            return "0"
        return "ERROR"
    except:
        return "ERROR"

@app.route('/device_status', methods=['GET'])
def device_status():
    return jsonify({"online": is_device_online()})

@app.route('/get_pin', methods=['GET'])
def get_pin():
    try:
        record_heartbeat()
        doc = settings_collection.find_one({"type": "master_pin"})
        return jsonify({"pin": str(doc["pin"])}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/update_pin', methods=['POST'])
def update_pin():
    try:
        record_heartbeat()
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
    return render_template_string(DASHBOARD_HTML, logs=logs_list, device_online=is_device_online())

@app.route('/web_unlock', methods=['POST'])
def web_unlock():
    settings_collection.update_one(
        {"type": "unlock_source"},
        {"$set": {"source": "WEB", "ts": datetime.now()}},
        upsert=True
    )
    requests.get(f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&v4=1", timeout=5)
    return jsonify({"success": True})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
