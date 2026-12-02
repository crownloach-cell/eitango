# Gemini作問のセットアップ

GitHub Pagesは引き続きアプリを配信します。作問APIは個人用Cloudflare Workerとして別に配置します。Worker名を指定して、server/gemini-worker.mjs をエントリポイントとしてデプロイしてください。必要な設定は以下です。

- APP_ORIGIN: https://crownloach-cell.github.io （パスや末尾スラッシュを含めない）
- GEMINI_MODEL: 利用するGoogle AI Studioプロジェクトで利用可能な構造化出力対応モデルのID（models/ は含めない）
- GEMINI_API_KEY: Google AI StudioのAPIキー。Workerのシークレットとして登録
- AUTHOR_TOKEN: 作問用の十分長いランダムなアクセスコード。Workerのシークレットとして登録

単語帳で作問ボタンを押し、作問用アクセスコードを入力します。公開版の送信先は js/app.js の GEMINI_DRAFTS_URL で指定します。別のWorkerを運用する場合はそのHTTPS URL（末尾は /drafts）を指定してアプリをビルドしてください。自分専用の端末では「この端末にアクセスコードを保存する」を選べます。コードはブラウザ内に保存され、バックアップには入りません。「データ管理 → Gemini作問」で保存を解除できます。GoogleのAPIキーはアプリに入力しません。送信するのは選んだ単語と登録済みメモだけです。Gemini APIの利用枠・課金はGoogle AI Studio側で確認してください。

作問待ちから最大5語、または単語詳細から1語を依頼できます。初版は「共通単語探し」形式です。単語の詳細で下書きの英文・訳・選択肢・正解を確認し、「出題に追加」を押すと参加できます。下書きと承認済みの問題は、バックアップにも含まれます。

英文から作問するとき、アプリは同じWorkerの `/drafts?mode=expression` を使います。Workerを更新する場合は server/gemini-worker.mjs の全文を差し替えてデプロイします。既存の環境変数を引き継げます。
