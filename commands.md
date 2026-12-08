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
