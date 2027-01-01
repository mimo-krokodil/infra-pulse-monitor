DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Infra Pulse Monitor // Observability</title>
  <style>
    :root {
      --bg: #060913;
      --card: #0d1424;
      --border: rgba(255,255,255,0.09);
      --cyan: #00f5d4;
      --green: #38e54d;
      --red: #ff3b6b;
      --text: #e6f1ff;
      --muted: #8a9bb8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: radial-gradient(circle at top right, #101b36, var(--bg) 55%);
      color: var(--text);
      font-family: ui-monospace, 'Cascadia Code', 'JetBrains Mono', monospace;
      min-height: 100vh;
      padding: 28px;
    }
    .wrap { max-width: 1040px; margin: 0 auto; }
    header {
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 16px; margin-bottom: 24px; padding-bottom: 18px; border-bottom: 1px solid var(--border);
    }
    h1 { font-size: 22px; letter-spacing: 0.06em; color: var(--cyan); }
    .sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
    .links { display: flex; gap: 10px; }
    .pill {
      text-decoration: none; color: var(--text); font-size: 12px; padding: 7px 12px;
      border: 1px solid var(--border); border-radius: 6px; background: var(--card);
    }
    .pill:hover { border-color: var(--cyan); color: var(--cyan); }
    .summary {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px; margin-bottom: 22px;
    }
    .stat {
      background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px;
    }
    .stat-label { font-size: 11px; color: var(--muted); text-transform: uppercase; }
    .stat-val { font-size: 24px; font-weight: 700; margin-top: 6px; }
    .grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px;
    }
    .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px;
    }
    .card-top { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
    .target-name { font-size: 15px; font-weight: 700; }
    .badge {
      font-size: 11px; font-weight: 700; padding: 3px 9px; border-radius: 999px;
    }
    .up { background: rgba(56,229,77,0.15); color: var(--green); border: 1px solid rgba(56,229,77,0.4); }
    .down { background: rgba(255,59,107,0.15); color: var(--red); border: 1px solid rgba(255,59,107,0.4); }
    .url { font-size: 11px; color: var(--muted); margin: 6px 0 14px; word-break: break-all; }
    .meta { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); margin-bottom: 12px; }
    .bars { display: flex; align-items: flex-end; gap: 4px; height: 34px; }
    .bar { flex: 1; background: rgba(0,245,212,0.55); border-radius: 2px 2px 0 0; min-height: 4px; }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>INFRA PULSE MONITOR</h1>
        <div class="sub">Real-time Uptime, Latency &amp; SSL Observability · Auto-refreshes every 5s</div>
      </div>
      <div class="links">
        <a class="pill" href="/metrics" target="_blank">/metrics (Prometheus)</a>
        <a class="pill" href="/api/status" target="_blank">/api/status (JSON)</a>
      </div>
    </header>

    <section class="summary" id="summary"></section>
    <section class="grid" id="cards"></section>
  </div>

  <script>
    async function refresh() {
      const res = await fetch('/api/status');
      const data = await res.json();
      const targets = data.targets || [];
      const upCount = targets.filter(t => t.up).length;
      const avgLat = targets.length
        ? Math.round(targets.reduce((a, b) => a + b.latency_ms, 0) / targets.length)
        : 0;

      document.getElementById('summary').innerHTML = `
        <div class="stat"><div class="stat-label">Targets Up</div><div class="stat-val" style="color: var(--green)">${upCount} / ${targets.length}</div></div>
        <div class="stat"><div class="stat-label">Avg Latency</div><div class="stat-val" style="color: var(--cyan)">${avgLat} ms</div></div>
        <div class="stat"><div class="stat-label">Last Poll</div><div class="stat-val" style="font-size:14px; margin-top:12px">${targets[0]?.last_checked || 'Pending...'}</div></div>
      `;

      document.getElementById('cards').innerHTML = targets.map(t => {
        const maxH = Math.max(100, ...(t.history_ms || [100]));
        const bars = (t.history_ms || []).map(ms => {
          const pct = Math.max(12, Math.min(100, Math.round((ms / maxH) * 100)));
          return `<div class="bar" style="height:${pct}%" title="${ms} ms"></div>`;
        }).join('');
        const sslText = t.ssl_days_remaining !== null ? `${t.ssl_days_remaining}d SSL` : 'No SSL';
        return `
          <div class="card">
            <div class="card-top">
              <span class="target-name">${t.name}</span>
              <span class="badge ${t.up ? 'up' : 'down'}">${t.up ? 'UP' : 'DOWN'}</span>
            </div>
            <div class="url">${t.url}</div>
            <div class="meta">
              <span>HTTP ${t.status_code || 'ERR'}</span>
              <span>${t.latency_ms} ms</span>
              <span>${sslText}</span>
            </div>
            <div class="bars">${bars}</div>
          </div>
        `;
      }).join('');
    }
    refresh();
    setInterval(refresh, 5000);
  </script>
</body>
</html>
"""
