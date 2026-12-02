# Gemini作問のセットアップ

GitHub Pagesは引き続きアプリを配信します。作問APIは個人用Cloudflare Workerとして別に配置します。Worker名を指定して、server/gemini-worker.mjs をエントリポイントとしてデプロイしてください。必要な設定は以下です。

- APP_ORIGIN: https://crownloach-cell.github.io （パスや末尾スラッシュを含めない）
- GEMINI_MODEL: 利用するGoogle AI Studioプロジェクトで利用可能な構造化出力対応モデルのID（models/ は含めない）
- GEMINI_API_KEY: Google AI StudioのAPIキー。Workerのシークレットとして登録
- AUTHOR_TOKEN: 作問用の十分長いランダムなアクセスコード。Workerのシークレットとして登録

単語帳で作問ボタンを押し、WorkerのHTTPS URL（末尾は /drafts）と作問用アクセスコードを入力します。GoogleのAPIキーはアプリに入力しません。接続情報は開いているページのメモリのみで保持します。送信するのは選んだ単語と登録済みメモだけです。Gemini APIの利用枠・課金はGoogle AI Studio側で確認してください。

作問待ちから最大5語、または単語詳細から1語を依頼できます。初版は「共通単語探し」形式です。単語の詳細で下書きの英文・訳・選択肢・正解を確認し、「出題に追加」を押すと参加できます。下書きと承認済みの問題は、バックアップにも含まれます。
