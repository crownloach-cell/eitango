# 開発エージェント向けメモ（Codex・Claude 共通）

英単語シャッフルパズル。ビルド不要の HTML/CSS/JS（ESモジュール）。詳しい構成・仕様は README.md。

## 作業の進め方

- main に直接 push せず、作業ブランチ → PR にする。
- gh-pages（公開先 https://crownloach-cell.github.io/eitango/ ）への反映は、ユーザーの指示があるときだけ行う。手順：`python3 tools/build_pages.py` で dist/pages を作り、その中身を gh-pages に上書きコミット（メッセージ `Publish YYYY-MM-DD eitango-<hash>`）。

## 確認コマンド

- 単体テスト：`TZ=Asia/Tokyo node --test tests/core.test.mjs tests/drama.test.mjs`（PR 前に全件合格させる）
- 出題の偏り：`node tools/sim_repeats.mjs`（出題・習得記録のロジックを変えたとき。目安は README「出題の重複を避けるルール」）
- ブラウザE2E：`python3 tests/e2e.py` ほか。2026-12-06 時点で、単語帳まわりの画面変更（PR #6〜#11）に追従しておらず「取り込み」ボタン待ちで止まる（main でも同じ）。直すときはボタン名を現在の画面（「単語を追加」など）に合わせる。

## 壊してはいけない出題・記録のルール

- 習得段階は「別日かつ別の例文でヒントなし正解」のときだけ進む（`js/core/progress.js`）。
- 別日に同じ例文で正解したときは、段階は進めず、期限を今の段階の間隔ぶん延ばす。期限切れのまま残すと同じ問題が出続ける（2026-12-06 修正）。
- 最近出た問題（直近2ラウンド・24時間以内）は在庫が足りるあいだは出さない。復習枠（due）は、最後に段階を上げたときと別の例文の問題だけ（`js/core/select.js`）。
- 1ラウンドは標準8問（各形式2問）、同じ形式の連続なし、同じ単語は2問まで、未承認の問題は出さない。
