# ノジマのビルドアップ図示（fmlens 7試合）

全フレームの選手座標とボール保持者遷移をプログラム抽出したもの。図は [buildup-2029-30.html](buildup-2029-30.html)、生データは [buildup-data.json](buildup-data.json)、抽出スクリプトは `tools/fmlens/buildup.mjs`。

座標の読み方: `ay` は攻撃方向の位置（0=ハーフウェイ、+50=相手ゴール、-50=自陣ゴール）、`lx` は左右（+が左サイド）。保持者遷移3,041回をパス受け手推定として扱う（成功パス3,267本と同規模。ルーズボール回収を含み、保持者が記録されないパスは漏れる）。PK戦等のperiod 3は除外。

## 結論

1. **形は左右非対称のワイド保持**。保持時の平均位置はKitahara（lx+17.0, ay-1.0）とShimabukuro（lx-18.4, ay-2.4）が両端で幅を取り、CB2枚はay-12前後、Barreirosは中央ay-2.7、Hazekawaは左寄り（lx+5.3, ay+2.8）、Sasaiは右寄りの高い位置（lx-6.5, ay+8.3）。Viklund（lx+12.4, ay+13.3）は内側、Tomoe（lx-18.2, ay+10.2）は大外、Otakeは中央ay+15.9。
2. **最太の経路は右サイド**。保持者遷移の最多はShimabukuro→Tomoe 108回（平均+13.0m前進）、次いでKitahara→Viklund 83回（+14.6m）。CB同士の横パス（Sokolowska→Tsutsui 65、Tsutsui→Sokolowska 61）とTomoe→Sasai 67回が骨格で、サイドで受けて内側へ戻す形が見える。
3. **前進は中盤まで左右均等、最後は右**。自陣起点の保持346局面のうちハーフウェイ到達242（70%）、ファイナルサード到達176（51%）。ハーフウェイ通過チャンネルは左96・右95・中央51、ファイナルサード進入は右85・左67・中央24。
4. **GKはまずCBへ預ける**。GKからの遷移113回、平均22.4m、40m超は14回。受け手はTsutsui 35回、Sokolowska 31回、Kitahara 12回。GK起点の保持100局面はファイナルサード到達40%。
5. **自陣でのロストは少ない**。自陣起点の保持が自陣で相手保持へ移ったのは4局面のみ。ロスト位置は中盤50、敵陣67。ビルドアップの失敗は自陣で奪われる形より、中盤で止まって敵陣で終わる形が中心。

## 平均ポジション（7試合集計）

| 選手 | 単位 | 保持時lx | 保持時ay | 非保持時lx | 非保持時ay |
|---|---|---:|---:|---:|---:|
| Iwasaki | GK | -0.5 | -45.6 | +0.0 | -44.7 |
| Kitahara | DF | +17.0 | -1.0 | +15.2 | -12.8 |
| Tsutsui | DF | +5.2 | -11.8 | +4.1 | -17.7 |
| Sokolowska | DF | -5.7 | -12.6 | -3.7 | -18.1 |
| Shimabukuro | DF | -18.4 | -2.4 | -15.0 | -13.3 |
| Barreiros | DM/CM | +0.1 | -2.7 | +0.6 | -6.7 |
| Hazekawa | DM/CM | +5.3 | +2.8 | +4.5 | -3.1 |
| Sasai | DM/CM | -6.5 | +8.3 | -4.9 | -0.9 |
| Viklund | 前線 | +12.4 | +13.3 | +12.3 | +2.2 |
| Otake | 前線 | -0.2 | +15.9 | +0.1 | +3.8 |
| Tomoe | 前線 | -18.2 | +10.2 | -13.8 | +1.7 |
| Nagao | DF | +18.1 | -3.9 | +14.1 | -11.8 |
| Ohashi | DF | -3.4 | -11.4 | -1.5 | -16.4 |
| Kiryu | DF | -17.8 | +2.5 | -15.1 | -2.5 |
| Nakao | DM/CM | -1.4 | -4.2 | +0.0 | -6.1 |
| Hamada | 前線 | -1.9 | +10.9 | -0.1 | +5.2 |
| Kamogawa | DM/CM | +7.3 | +7.7 | +5.4 | +4.2 |
| Ikeda | GK | -0.2 | -46.0 | -0.1 | -44.5 |

非保持時は全体が約7〜11m下がり、Otakeはay+15.9→+3.8まで戻る。保持時のチーム幅は約45m、長さ約35m。非保持時は幅約36m、長さ約27mに圧縮する（試合別表参照）。

## パスネットワーク上位

| 経路 | 回数 | 平均距離 | 平均前進 |
|---|---:|---:|---:|
| Shimabukuro→Tomoe | 108 | 14.4m | +13.0m |
| Kitahara→Viklund | 83 | 16.8m | +14.6m |
| Tomoe→Sasai | 67 | 12.1m | +3.0m |
| Sokolowska→Tsutsui | 65 | 18.1m | -3.2m |
| Tsutsui→Sokolowska | 61 | 19.4m | -2.5m |
| Sokolowska→Shimabukuro | 59 | 15.7m | +6.3m |
| Kitahara→Hazekawa | 58 | 11.4m | +0.2m |
| Tsutsui→Kitahara | 57 | 16.1m | +7.1m |
| Sasai→Tomoe | 57 | 15.4m | +7.4m |
| Tomoe→Shimabukuro | 54 | 11.9m | -9.6m |
| Hazekawa→Barreiros | 52 | 9.2m | -1.2m |
| Viklund→Kitahara | 52 | 11.2m | -3.7m |
| Barreiros→Kitahara | 49 | 15.5m | +4.9m |
| Hazekawa→Viklund | 48 | 18m | +13.4m |
| Tsutsui→Hazekawa | 47 | 14.8m | +13.5m |

遷移の発生ゾーンは自陣から959、中盤から1403、敵陣から679。方向は前進（5m超）1386、横/維持930、後退（5m超）725。

## 試合別

| 日付 | 試合 | 保持時幅 | 保持時長さ | 重心ay | 自陣起点保持 | FT到達率 |
|---|---|---:|---:|---:|---:|---:|
| 2029-08-26 | Nojima Stella Sagamihara 3-0 AC Nagano Parceiro | 45.1m | 35.2m | +2.7 | 43 | 51% |
| 2029-09-01 | Albirex Niigata 0-2 Nojima Stella Sagamihara | 44.2m | 34.1m | -0.2 | 51 | 31% |
| 2029-09-16 | Nojima Stella Sagamihara 0-0 Nippon TV Tokyo Beleza | 46.4m | 34.9m | +1.0 | 52 | 65% |
| 2029-09-26 | Cerezo Osaka Yanmar 1-4 Nojima Stella Sagamihara | 45.3m | 34.5m | -0.6 | 61 | 44% |
| 2029-10-07 | Nojima Stella Sagamihara 1-0 Chifure AS Elfen Saitama | 45.5m | 36.2m | +4.5 | 50 | 56% |
| 2029-10-13 | Nojima Stella Sagamihara 1-1 JEF United Chiba | 46.6m | 34.7m | +3.7 | 42 | 57% |
| 2029-10-20 | 日テレ・東京ヴェルディベレーザ 3-1 ノジマステラ神奈川相模原 | 44.5m | 36.1m | +0.1 | 47 | 53% |

## 読みと注意

- Sasaiの平均位置が右寄りで高いのは、Tomoe→Sasaiの内側への戻しを受ける位置と整合する。左はKitahara→Viklund→Kitahara/Hazekawaの循環、右はShimabukuro→Tomoe→Sasaiの縦と内側が主経路。
- 中央チャンネルからのファイナルサード進入は24回と少なく、ポケット（Otake落とし→Sasai追い越し）が低頻度だった既存所見と整合する。中央突破よりサイド経由が既定路線。
- 保持局面はpossessionTeamの連続区間で分割するため、1回の攻撃が複数局面に割れる場合がある。シュート到達率は低めに出るので、絶対値よりチャンネル比と到達率の比較に使う。
- 次の抽出課題: 保持局面を「相手保持が一定時間続くまで」で再結合し、攻撃1回単位の成否にする。クロスの高さ（ballZ）と合わせ、右進入→クロスの質を判定する。
