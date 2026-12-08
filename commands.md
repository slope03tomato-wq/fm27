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

## AIキャリア画面共有（TightVNC＋Tailscale、2026-12-08切替）

統括が監督になる別キャリア専用。Pythonエージェント方式は使わない。
Tailscale導入済みが前提。設計と安全策の詳細は `common/ai-manager-career.md`。

### 1. TightVNCを入れる（1回だけ）

PowerShellで実行する。管理者権限を求められたら許可する。

```powershell
winget install --id GlavSoft.TightVNC -e
```

うまく行かなければ https://www.tightvnc.com/download.php のインストーラを使い、
Serverコンポーネントを選ぶ。

インストール中／設定画面でパスワードを設定する。

- Primary password：操作用。Windowsのパスワードとは別のもの。
- View-only password：閲覧専用。Primaryとは別のもの。
- 管理用パスワード：設定変更の保護用。

パスワードはこのファイルにもチャットにも書かない。
TightVNC Server設定の Access Control で、接続元をClaudeのTailscale IPだけ許可し、
それ以外は拒否にする。ファイル転送とクリップボード共有は無効化できれば無効にする。

### 2. ファイアウォールをTailscale経由だけに絞る（1回だけ、管理者PowerShell）

1行目の `$claudeIp` をClaudeのTailscale IPに置き換えてから、ブロックを貼る。
ルーターのポート開放はしない。

```powershell
$claudeIp = "100.x.x.x"   # ← MuseのTailscale IPに置き換える
$pcIp = (tailscale ip -4 | Select-Object -First 1).Trim()
Write-Host "PC Tailscale IP: $pcIp"
# インストーラが作った広い許可ルールがあれば無効化する
Get-NetFirewallRule -DisplayName "*TightVNC*" -ErrorAction SilentlyContinue |
  Disable-NetFirewallRule
Remove-NetFirewallRule -DisplayName "FM27 VNC via Tailscale only" -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "FM27 VNC via Tailscale only" `
  -Direction Inbound -Protocol TCP -LocalPort 5900 `
  -LocalAddress $pcIp -RemoteAddress $claudeIp -Action Allow | Out-Null
Write-Host "firewall: 5900 allowed only from $claudeIp to $pcIp"
```

### 3. セッション開始（毎回）

1. AIキャリア専用セーブ（ファイル名に `AI-CAREER`）をロードする。
   本キャリアのセーブは開かない。
2. セーブファイルを `%USERPROFILE%\fm27-ai-backups\YYYYMMDD-HHMM\` へコピーする。
3. FM27はウィンドウ表示、表示スケール100%。セッション中に解像度を変えない。
4. TightVNC Serverを起動する（管理者PowerShell）。

```powershell
Start-Service tvnserver
Get-NetTCPConnection -LocalPort 5900 -State Listen
tailscale ip -4
```

`5900` がListenになっていれば成功。表示されたPCのTailscale IPをClaudeへ知らせる。
関係ないアプリと通知は閉じておく（デスクトップ全体が共有されるため）。

### 4. セッション終了（毎回）

```powershell
Stop-Service tvnserver
```

常駐させず、使うときだけ起動する。止めれば即座に遮断できる。
操作中はマウス／キーに触れない。割り込みたいときは声をかけるかサービスを停止する。

### 認証なし設定（Tailscale内限定）
TightVNC Serverの設定で、Primary passwordを空にし、認証なしを許可する。接続元はClaudeのTailscale IPだけに制限し、セッション時だけ起動する。

### VNC認証を無効化（管理者PowerShell）
```powershell
Set-ItemProperty -Path "HKLM:\SOFTWARE\TightVNC\Server" -Name UseVncAuthentication -Value 0
Restart-Service tvnserver
```

### TightVNCをユーザーセッションで起動（管理者PowerShellでサービス停止後、通常PowerShell）
```powershell
Stop-Service tvnserver
Start-Process "C:\Program Files\TightVNC\tvnserver.exe" -ArgumentList "-run"
```

### TightVNC確認
```powershell
Get-Process tvnserver -ErrorAction SilentlyContinue
Get-NetTCPConnection -LocalPort 5900 -State Listen -ErrorAction SilentlyContinue
& "C:\Program Files\TightVNC\tvnserver.exe" -run
```

### TightVNC再起動（管理者PowerShell）
```powershell
Stop-Service tvnserver -ErrorAction SilentlyContinue
Stop-Process -Name tvnserver -Force -ErrorAction SilentlyContinue
Start-Service tvnserver
Get-NetTCPConnection -LocalPort 5900 -State Listen
```

### UltraVNCを試す（管理者PowerShell）
```powershell
winget install --id uvncbvba.UltraVNC -e
```
インストール後、UltraVNC Serverを起動し、認証なし・接続元制限を設定する。

### UltraVNC起動（管理者PowerShell）
```powershell
Stop-Service tvnserver -ErrorAction SilentlyContinue
Start-Process "C:\Program Files\uvnc bvba\UltraVNC\winvnc.exe"
```
起動後、タスクトレイのUltraVNCアイコンから設定を開き、パスワードを設定する。

### UltraVNCの場所を探す
```powershell
Get-ChildItem "C:\Program Files" -Recurse -Filter winvnc.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
```

### UltraVNC起動（正しいパス）
```powershell
Stop-Service tvnserver -ErrorAction SilentlyContinue
Start-Process "C:\Program Files\uvnc\UltraVNC\winvnc.exe"
```

### UltraVNC認証なし（管理者PowerShell）
```powershell
Stop-Process -Name winvnc -Force -ErrorAction SilentlyContinue
$ini = "C:\Program Files\uvnc\UltraVNC\ultravnc.ini"
(Get-Content $ini) -replace 'AuthRequired=1','AuthRequired=0' -replace '^passwd=.*','passwd=' -replace '^passwd2=.*','passwd2=' | Set-Content $ini
Start-Process "C:\Program Files\uvnc\UltraVNC\winvnc.exe"
```

### ultravnc.iniを探す
```powershell
Get-ChildItem "C:\Program Files\uvnc" -Recurse -Filter ultravnc.ini -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
Get-ChildItem "C:\ProgramData" -Recurse -Filter ultravnc.ini -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
```
