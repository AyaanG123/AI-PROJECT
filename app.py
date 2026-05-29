import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from predictor import Predictor

HOST = "localhost"
PORT = 8000
predictor = Predictor()

HTML = r"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8" />
  <title>TruthLens AI - PyTorch News Classifier</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 30px; color: #1f2937; }
    .container { max-width: 920px; margin: auto; background: white; padding: 28px; border-radius: 16px; box-shadow: 0 8px 30px rgba(0,0,0,.08); }
    h1 { margin-top: 0; }
    textarea { width: 100%; min-height: 180px; padding: 14px; font-size: 16px; border: 1px solid #cbd5e1; border-radius: 12px; box-sizing: border-box; }
    button { margin-top: 12px; padding: 12px 18px; border: none; border-radius: 10px; background: #111827; color: white; font-size: 16px; cursor: pointer; }
    button:hover { background: #374151; }
    .result { margin-top: 22px; padding: 18px; border-radius: 12px; background: #f8fafc; border: 1px solid #e2e8f0; }
    .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 12px; }
    .card { background: white; padding: 14px; border-radius: 12px; border: 1px solid #e5e7eb; }
    .bar { height: 12px; background: #e5e7eb; border-radius: 999px; overflow: hidden; margin-top: 6px; }
    .fill { height: 100%; background: #111827; }
    .small { color: #64748b; font-size: 14px; }
    code { background: #eef2ff; padding: 2px 6px; border-radius: 6px; }
  </style>
</head>
<body>
  <div class="container">
    <h1>TruthLens AI</h1>
    <p class="small">PyTorch neural-network news style classifier. This does not prove truth; it detects whether the writing resembles real or fake examples from the training dataset.</p>
    <textarea id="text" placeholder="Paste a headline or article here..."></textarea>
    <button onclick="analyze()">Analyze Text</button>
    <div id="output"></div>
  </div>
<script>
async function analyze() {
  const text = document.getElementById('text').value;
  const output = document.getElementById('output');
  if (!text.trim()) {
    output.innerHTML = '<div class="result">Enter some text first.</div>';
    return;
  }
  output.innerHTML = '<div class="result">Analyzing...</div>';
  const res = await fetch('/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: 'text=' + encodeURIComponent(text)
  });
  const data = await res.json();
  const label = data.prediction === 'fake' ? 'Potentially Unreliable / Fake-style' : 'Real-style / More Neutral';
  output.innerHTML = `
    <div class="result">
      <h2>${label}</h2>
      <p><b>Confidence:</b> ${data.confidence}%</p>
      <div class="grid">
        <div class="card"><b>Fake-style probability</b><div class="bar"><div class="fill" style="width:${data.probabilities.fake}%"></div></div><p>${data.probabilities.fake}%</p></div>
        <div class="card"><b>Real-style probability</b><div class="bar"><div class="fill" style="width:${data.probabilities.real}%"></div></div><p>${data.probabilities.real}%</p></div>
        <div class="card"><b>Clickbait score</b><div class="bar"><div class="fill" style="width:${data.clickbait_score}%"></div></div><p>${data.clickbait_score}/100</p></div>
        <div class="card"><b>Emotional language score</b><div class="bar"><div class="fill" style="width:${data.emotional_score}%"></div></div><p>${data.emotional_score}/100</p></div>
      </div>
      <p><b>Flagged phrases:</b> ${data.flagged_phrases.length ? data.flagged_phrases.join(', ') : 'None'}</p>
      <p><b>Flagged words:</b> ${data.flagged_words.length ? data.flagged_words.join(', ') : 'None'}</p>
      <p class="small">The neural network predicts the class. The clickbait/emotion scores are extra explanation features added on top.</p>
    </div>`;
}
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def _send(self, content, status=200, content_type="text/html"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        if isinstance(content, str):
            content = content.encode("utf-8")
        self.wfile.write(content)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self._send(HTML)
        else:
            self._send("Not found", 404, "text/plain")

    def do_POST(self):
        if self.path != "/predict":
            self._send("Not found", 404, "text/plain")
            return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        text = parse_qs(body).get("text", [""])[0]
        result = predictor.predict(text)
        self._send(json.dumps(result), 200, "application/json")

if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), Handler)
    print(f"TruthLens AI running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()
