# PCコマンド置き場

## fmlensをOneDriveへ定期コピー（再コピー防止版、2026-12-08更新）

旧robocopy方式は、OneDrive側で削除した読み込み済みファイルを
「宛先にない」と判断して再コピーしてしまう。
代わりに、コピー済みファイル名をPC側に記録し、新規だけをコピーする。

### 1. スクリプトを作る（1回だけ）

メモ帳に下を貼り付け、`%USERPROFILE%\fmlens-copy.ps1` として保存する。
1行目の出力フォルダのパスだけ自分の環境に置き換える
（エクスプローラーで `*.fmlens` を検索するとフォルダが分かる）。

```powershell
$src = "出力フォルダのパス"
$dst = (Get-ChildItem "$env:USERPROFILE\OneDrive" -Directory -Recurse -Filter Captures |
  Sort-Object { $_.FullName.Length } | Select-Object -First 1).FullName
$state = "$env:USERPROFILE\fmlens-copied.txt"
$seed = @(
  '2029-08-26-Nojima_Stella_Sagamihara-vs-AC_Nagano_Parceiro-3-0_14_mhiq.fmlens',
  '2029-09-01-Albirex_Niigata-vs-Nojima_Stella_Sagamihara-0-2_13_doir.fmlens',
  '2029-09-16-Nojima_Stella_Sagamihara-vs-Nippon_TV_Tokyo_Beleza-0-0_12_82da.fmlens',
  '2029-09-22-Nojima_Stella_Sagamihara-vs-RB_Omiya_Ardija-0-0.fmlens',
  '2029-09-26-Cerezo_Osaka_Yanmar-vs-Nojima_Stella_Sagamihara-1-4_11_wjyw.fmlens',
  '2029-10-07-Nojima_Stella_Sagamihara-vs-Chifure_AS_Elfen_Saitama-1-0_10_naf3.fmlens',
  '2029-10-13-Nojima_Stella_Sagamihara-vs-JEF_United_Chiba-1-1_9_7fz8.fmlens',
  '2029-10-20-_______________-vs-____________-3-1_8_pzu9.fmlens'
)
if (-not (Test-Path $state)) { $seed | Set-Content $state }
$done = @(Get-Content $state)
Write-Host "copy to: $dst"
Get-ChildItem $src -Filter *.fmlens |
  Where-Object { $done -notcontains $_.Name } |
  ForEach-Object {
    Copy-Item $_.FullName $dst
    Add-Content $state $_.Name
    Write-Host "copied: $($_.Name)"
  }
```

上の `$seed` は2026-12-08までに読み込み済みの8件。
初回実行でこの8件が再コピーされるのを防ぐ。

### 2. 手動で1回試す

```bat
powershell -ExecutionPolicy Bypass -File "%USERPROFILE%\fmlens-copy.ps1"
```

`copy to:` がOneDriveのCapturesフォルダで、
読み込み済み8件がコピーされなければ成功。

### 3. 30分ごとに自動化（旧タスクがあれば上書き）

```bat
schtasks /create /tn "fmlens-copy" /tr "powershell -ExecutionPolicy Bypass -File \"%USERPROFILE%\fmlens-copy.ps1\"" /sc minute /mo 30 /f
```

これで新規fmlensだけがOneDriveへ届き、
読み込み後にOneDrive側を削除しても再コピーされない。

## AIキャリア用エージェント構築（2026-12-08追加、一括貼り付け）

統括が監督になる別キャリア専用。PowerShell に下のブロックを丸ごと貼り付けて実行する。
やること：`%USERPROFILE%\fm27-ai-agent` を作り、venv と必要ライブラリを用意し、
エージェント本体・設定（dry-run）・起動／停止スクリプトを書き出す。
ゲーム本体やセーブには触れない。Tailscale 本体の導入は別途（未導入なら
https://tailscale.com/download/windows から入れ、同じアカウントでサインイン）。

前提：Python 3.11+（`py -3 --version` で確認）。OCR 用 Tesseract は任意で、
無ければスクリーンショットを Muse が直接読む運用になる。

```powershell
$ErrorActionPreference = "Stop"
$root = "$env:USERPROFILE\fm27-ai-agent"
New-Item -ItemType Directory -Force $root | Out-Null
py -3 -m venv "$root\.venv"
& "$root\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$root\.venv\Scripts\python.exe" -m pip install mss pyautogui Pillow pytesseract
@'
"""FM27 AI-manager PC agent: screenshot/OCR + guarded click/key API.
Binds to the Tailscale IPv4 address when available, otherwise localhost.
Never binds to 0.0.0.0. Dry-run is the default in config.json.
"""
import base64, hashlib, io, json, secrets, subprocess, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import mss
import pyautogui
from PIL import Image

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
TOKEN = CONFIG["token"]
DRY_RUN = bool(CONFIG.get("dry_run", True))
MAX_ACTIONS = int(CONFIG.get("max_actions_per_session", 50))
ALLOWED_KEYS = {"esc", "enter", "space", "tab", "up", "down", "left", "right"}
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25

state = {"actions": 0, "proposal": None, "latest_hash": None}

def log(event):
    rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%S"), **event}
    with (ROOT / "agent-log.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

def screenshot():
    with mss.mss() as sct:
        mon = sct.monitors[1]
        shot = sct.grab(mon)
        img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
    buf = io.BytesIO(); img.save(buf, format="PNG")
    png = buf.getvalue()
    digest = hashlib.sha256(png).hexdigest()
    state["latest_hash"] = digest
    return img, png, digest

def ocr(img):
    try:
        import pytesseract
        return pytesseract.image_to_string(img, lang="jpn+eng")
    except Exception as e:
        return f"[OCR unavailable: {e}]"

def stopped():
    return (ROOT / "STOP").exists()

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    def _auth(self):
        return secrets.compare_digest(self.headers.get("X-Agent-Token", ""), TOKEN)

    def do_GET(self):
        if not self._auth(): return self._send(401, {"error": "unauthorized"})
        if self.path == "/health":
            return self._send(200, {"ok": True, "dry_run": DRY_RUN,
                                    "actions": state["actions"], "stopped": stopped()})
        if self.path in ("/screenshot", "/ocr"):
            img, png, digest = screenshot()
            out = {"sha256": digest, "width": img.width, "height": img.height}
            if self.path == "/screenshot":
                out["png_base64"] = base64.b64encode(png).decode()
            else:
                out["text"] = ocr(img)
            return self._send(200, out)
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._auth(): return self._send(401, {"error": "unauthorized"})
        length = int(self.headers.get("Content-Length", 0))
        try: req = json.loads(self.rfile.read(length) or b"{}")
        except Exception: return self._send(400, {"error": "bad json"})

        if self.path == "/stop":
            (ROOT / "STOP").write_text("stop", encoding="utf-8")
            log({"event": "stop"}); return self._send(200, {"stopped": True})

        if stopped(): return self._send(423, {"error": "STOP file present"})
        if state["actions"] >= MAX_ACTIONS:
            return self._send(429, {"error": "action limit reached"})

        if self.path == "/propose":
            # req: {kind:click|key, x,y (0-1000), key, expected_text, reason}
            kind = req.get("kind")
            if kind == "click":
                x, y = req.get("x"), req.get("y")
                if not (isinstance(x, (int, float)) and isinstance(y, (int, float))
                        and 0 <= x <= 1000 and 0 <= y <= 1000):
                    return self._send(400, {"error": "x/y must be 0-1000"})
            elif kind == "key":
                if req.get("key") not in ALLOWED_KEYS:
                    return self._send(400, {"error": "key not allowed"})
            else:
                return self._send(400, {"error": "kind must be click or key"})
            nonce = secrets.token_urlsafe(16)
            state["proposal"] = {"nonce": nonce, "action": req,
                                 "expires": time.time() + 30}
            log({"event": "propose", "action": req})
            return self._send(200, {"nonce": nonce, "expires_in": 30,
                                    "dry_run": DRY_RUN})

        if self.path == "/execute":
            p = state["proposal"]
            if not p or req.get("nonce") != p["nonce"]:
                return self._send(409, {"error": "no matching proposal"})
            if time.time() > p["expires"]:
                state["proposal"] = None
                return self._send(409, {"error": "proposal expired; re-screenshot"})
            action = p["action"]; state["proposal"] = None
            img, png, digest = screenshot()
            expected = action.get("expected_text", "")
            if expected and expected not in ocr(img):
                log({"event": "abort_expected_text_missing", "action": action})
                return self._send(409, {"error": "expected_text not on screen",
                                        "sha256": digest})
            if DRY_RUN:
                log({"event": "dry_run", "action": action})
                return self._send(200, {"dry_run": True, "would_do": action})
            if action["kind"] == "click":
                px = int(img.width * action["x"] / 1000)
                py = int(img.height * action["y"] / 1000)
                pyautogui.click(px, py)
            else:
                pyautogui.press(action["key"])
            state["actions"] += 1
            log({"event": "executed", "action": action, "count": state["actions"]})
            time.sleep(1.0)
            img2, png2, digest2 = screenshot()
            return self._send(200, {"executed": action, "sha256_after": digest2,
                                    "actions": state["actions"]})
        return self._send(404, {"error": "not found"})

    def log_message(self, *args): pass

def bind_address():
    try:
        out = subprocess.run(["tailscale", "ip", "-4"], capture_output=True,
                             text=True, timeout=5)
        ip = out.stdout.strip().splitlines()[0].strip()
        if ip.startswith("100."): return ip
    except Exception:
        pass
    return "127.0.0.1"

if __name__ == "__main__":
    addr = bind_address()
    port = int(CONFIG.get("port", 8765))
    print(f"FM27 agent listening on {addr}:{port} dry_run={DRY_RUN}")
    print("Stop: create STOP file, POST /stop, Ctrl+C, or mouse to top-left corner")
    ThreadingHTTPServer((addr, port), Handler).serve_forever()
'@ | Set-Content "$root\agent.py" -Encoding UTF8
$token = [guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
@{ token = $token; dry_run = $true; port = 8765; max_actions_per_session = 50 } |
  ConvertTo-Json | Set-Content "$root\config.json" -Encoding UTF8
@"
Remove-Item "$root\STOP" -ErrorAction SilentlyContinue
& "$root\.venv\Scripts\python.exe" "$root\agent.py"
"@ | Set-Content "$root\start.ps1" -Encoding UTF8
"New-Item -ItemType File -Force `"$root\STOP`" | Out-Null" |
  Set-Content "$root\stop.ps1" -Encoding UTF8
New-Item -ItemType Directory -Force "$env:USERPROFILE\fm27-ai-backups" | Out-Null
Write-Host "installed: $root (dry_run=true)"
Write-Host "token is in $root\config.json - do not commit it to GitHub"
try { Write-Host ("tailscale ip: " + (tailscale ip -4)) }
catch { Write-Host "tailscale not found: agent will bind to 127.0.0.1 only" }
```

### 起動と確認

```powershell
powershell -ExecutionPolicy Bypass -File "$env:USERPROFILE\fm27-ai-agent\start.ps1"
```

`listening on 100.x.x.x:8765 dry_run=True` と出れば成功。
止めるときは Ctrl+C、または別窓で `stop.ps1` を実行する。

### セッション開始前チェック（毎回）

1. AIキャリア専用セーブ（ファイル名に `AI-CAREER`）をロード済みか。
2. セーブファイルを `%USERPROFILE%\fm27-ai-backups\` へ日時フォルダでコピー済みか。
3. エージェントが dry-run か実操作か、今回の承認範囲はどこまでか。

設計と安全策の詳細は `common/ai-manager-career.md` を参照。
