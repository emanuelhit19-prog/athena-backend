from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import sqlite3
import csv
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)  # allows your landing page to talk to this server

DB = "signups.db"

# ── Setup database ──────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS signups (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            email     TEXT NOT NULL UNIQUE,
            type      TEXT NOT NULL,  -- 'viewer' or 'streamer'
            joined_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ── Counts endpoint ─────────────────────────────────────────────────────────
@app.route("/counts")
def counts():
    conn = sqlite3.connect(DB)
    viewer_count = conn.execute("SELECT COUNT(*) FROM signups WHERE type='viewer'").fetchone()[0]
    streamer_count = conn.execute("SELECT COUNT(*) FROM signups WHERE type='streamer'").fetchone()[0]
    conn.close()
    return jsonify({ "viewer_count": viewer_count, "streamer_count": streamer_count })

# ── Signup endpoint ─────────────────────────────────────────────────────────
@app.route("/signup", methods=["POST"])
def signup():
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    signup_type = data.get("type", "viewer")  # 'viewer' or 'streamer'

    if not email or "@" not in email:
        return jsonify({ "success": False, "message": "Invalid email address." }), 400

    if signup_type not in ["viewer", "streamer"]:
        signup_type = "viewer"

    try:
        conn = sqlite3.connect(DB)
        conn.execute(
            "INSERT INTO signups (email, type, joined_at) VALUES (?, ?, ?)",
            (email, signup_type, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()

        # Get updated counts
        viewer_count  = conn.execute("SELECT COUNT(*) FROM signups WHERE type='viewer'").fetchone()[0]
        streamer_count = conn.execute("SELECT COUNT(*) FROM signups WHERE type='streamer'").fetchone()[0]
        conn.close()

        return jsonify({
            "success": True,
            "message": "You're on the list!",
            "viewer_count": viewer_count,
            "streamer_count": streamer_count
        })

    except sqlite3.IntegrityError:
        # Email already exists
        conn = sqlite3.connect(DB)
        viewer_count  = conn.execute("SELECT COUNT(*) FROM signups WHERE type='viewer'").fetchone()[0]
        streamer_count = conn.execute("SELECT COUNT(*) FROM signups WHERE type='streamer'").fetchone()[0]
        conn.close()
        return jsonify({
            "success": False,
            "message": "You're already on the list!",
            "viewer_count": viewer_count,
            "streamer_count": streamer_count
        })

# ── Dashboard to view signups ───────────────────────────────────────────────
@app.route("/signups")
def view_signups():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, email, type, joined_at FROM signups ORDER BY id DESC").fetchall()
    viewer_count  = conn.execute("SELECT COUNT(*) FROM signups WHERE type='viewer'").fetchone()[0]
    streamer_count = conn.execute("SELECT COUNT(*) FROM signups WHERE type='streamer'").fetchone()[0]
    conn.close()

    html = """
    <!DOCTYPE html>
    <html>
    <head>
      <title>Athena — Signups</title>
      <style>
        body { font-family: monospace; background: #05050a; color: #f1f0ff; padding: 40px; }
        h1 { color: #a78bfa; font-size: 28px; margin-bottom: 8px; }
        .stats { display: flex; gap: 40px; margin: 24px 0; }
        .stat { background: #0d0d18; border: 1px solid rgba(139,92,246,0.2); border-radius: 12px; padding: 20px 28px; }
        .stat-num { font-size: 40px; font-weight: bold; color: #a78bfa; }
        .stat-label { font-size: 12px; color: rgba(241,240,255,0.45); margin-top: 4px; letter-spacing: 1px; }
        .streamer-num { color: #ec4899; }
        table { width: 100%; border-collapse: collapse; margin-top: 24px; }
        th { text-align: left; padding: 12px 16px; font-size: 11px; letter-spacing: 2px; text-transform: uppercase; color: rgba(241,240,255,0.45); border-bottom: 1px solid rgba(139,92,246,0.2); }
        td { padding: 12px 16px; font-size: 14px; border-bottom: 1px solid rgba(139,92,246,0.08); }
        .viewer { color: #a78bfa; }
        .streamer { color: #ec4899; }
        .export-btn { background: linear-gradient(135deg, #8b5cf6, #06b6d4); border: none; border-radius: 8px; padding: 10px 24px; color: white; font-family: monospace; font-size: 13px; font-weight: bold; cursor: pointer; text-decoration: none; display: inline-block; margin-top: 24px; }
      </style>
    </head>
    <body>
      <h1>⚡ Athena — Signup Dashboard</h1>
      <p style="color:rgba(241,240,255,0.45); font-size:13px;">Real-time signups from your landing page</p>

      <div class="stats">
        <div class="stat">
          <div class="stat-num">{{ viewer_count }}</div>
          <div class="stat-label">🎧 VIEWERS</div>
        </div>
        <div class="stat">
          <div class="stat-num streamer-num">{{ streamer_count }}</div>
          <div class="stat-label">🎮 STREAMERS</div>
        </div>
        <div class="stat">
          <div class="stat-num" style="color:#34d399">{{ viewer_count + streamer_count }}</div>
          <div class="stat-label">⚡ TOTAL SIGNUPS</div>
        </div>
      </div>

      <a class="export-btn" href="/export">⬇ Export as CSV</a>

      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Email</th>
            <th>Type</th>
            <th>Joined</th>
          </tr>
        </thead>
        <tbody>
          {% for row in rows %}
          <tr>
            <td style="color:rgba(241,240,255,0.3)">{{ row[0] }}</td>
            <td>{{ row[1] }}</td>
            <td class="{{ row[2] }}">{{ '🎧 Viewer' if row[2] == 'viewer' else '🎮 Streamer' }}</td>
            <td style="color:rgba(241,240,255,0.4)">{{ row[3] }}</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </body>
    </html>
    """
    return render_template_string(html, rows=rows, viewer_count=viewer_count, streamer_count=streamer_count)

# ── Export CSV ──────────────────────────────────────────────────────────────
@app.route("/export")
def export_csv():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, email, type, joined_at FROM signups ORDER BY id ASC").fetchall()
    conn.close()

    def generate():
        yield "id,email,type,joined_at\n"
        for row in rows:
            yield f"{row[0]},{row[1]},{row[2]},{row[3]}\n"

    from flask import Response
    return Response(
        generate(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=athena-signups.csv"}
    )

# ── Run ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
