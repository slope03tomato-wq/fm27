# PCコマンド置き場

## fmlensをOneDriveへ定期コピー

まず出力フォルダを確認（エクスプローラーで *.fmlens を検索）。

```bat
robocopy "出力フォルダのパス" "%USERPROFILE%\OneDrive\動画\Captures" *.fmlens /XO
```

30分ごとに自動化:

```bat
schtasks /create /tn "fmlens-copy" /tr "robocopy \"出力フォルダのパス\" \"%USERPROFILE%\OneDrive\動画\Captures\" *.fmlens /XO" /sc minute /mo 30
```
