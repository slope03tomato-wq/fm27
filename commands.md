# PCコマンド置き場

## fmlensをOneDriveへ定期コピー

まず出力フォルダを確認（エクスプローラーで *.fmlens を検索）。

```bat
robocopy "C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\BepInEx\plugins\FMMatchLens\data\matches" "%USERPROFILE%\OneDrive\動画\Captures" *.fmlens /XO
```

30分ごとに自動化:

```bat
schtasks /create /tn "fmlens-copy" /tr "robocopy \"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\BepInEx\plugins\FMMatchLens\data\matches\" \"%USERPROFILE%\OneDrive\動画\Captures\" *.fmlens /XO" /sc minute /mo 30
```
