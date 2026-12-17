# Repository Agent Policy

## 目的

このリポジトリは、折れ線結び目のエネルギー降下、点群のパーシステントホモロジー、数値検査、可視化を再現可能な形で扱う個人研究プロジェクトである。

## 作業前に読む文書

- [README](README.md)
- [開発への参加](CONTRIBUTING.md)
- [文書一覧](docs/README.md)
- 既存研究との関係を変更するときは [技術サーベイ](docs/technical-survey.md)
- 数値モデルを変更するときは [Scholtes の離散 Möbius エネルギー](docs/scholtes-mobius-energy.md)、[Fukuhara 型エネルギー](docs/fukuhara-type-energy.md)、[閉等辺多角形上の最適化](docs/manifold-optimization.md)
- データ形式を変更するときは [出力データ](docs/data-analysis.md)
- 責務境界を変更するときは [実装の構成](docs/architecture.md)
- Review を行うときは [REVIEW.md](REVIEW.md)

## 実装原則

共通の実装規律は [Karpathy Guidelines の固定 revision](https://github.com/multica-ai/andrej-karpathy-skills/blob/64723a49ea6117894304eb491f0d32a60570bf45/skills/karpathy-guidelines/SKILL.md) を直接参照する。本文はこのリポジトリへ複製しない。

- 実装前に既存コード、数理上の前提、入出力、検証方法を確認する。
- 要求を満たす最小の変更を選び、将来用途だけを理由に抽象化や依存関係を増やさない。
- 無関係な整形、移動、rename、refactor を混ぜない。
- 観測可能な完了条件を定め、検証結果と未確認事項を分けて報告する。
- 不可逆な変更、公開範囲の変更、外部 service、課金、研究上の主張変更は人間が最終判断する。

## 数理と数値計算の境界

- 定義、仮定、既知結果、独自導出、数値的観察、未解決事項を区別する。
- 目的関数、定義域、制約、正規化、単位、境界条件、離散化を明示する。
- 有限精度の検査や有限標本の計算例を、一般的な定理、形式認証、収束保証として表現しない。
- 実装を変更した場合は、エネルギー減少、等辺制約、非隣接辺距離、自己交差検査、PH の規約に与える影響を確認する。
- 公開モデルの出典と、この実装固有の離散化・射影・更新則を混同しない。

## 実装と文書

- このリポジトリは個人研究プロジェクトである。リポジトリ自身や成果物を `product`、プロダクト、製品と呼ばず、文脈に応じてプロジェクト、研究、実装、システムを使う。外部仕様の正式名称や数学上の直積など、別概念の canonical term は維持する。
- 独自の数値幾何と最適化は C++20、PH 計算・集計・可視化は Python を基本とする。
- Module の行数は複雑性を調べる弱い signal としてだけ使い、行数だけを理由に分割しない。300 行未満は通常の範囲、300–500 行は凝集していれば許容、500–700 行は変更理由・分岐・状態・依存が増えている場合に責務を確認し、700–1000 行は自然な境界と file 間移動を比較する。1000 行超は原則として分割候補だが、単一 algorithm、生成 code、宣言的 data 等の保持理由を説明できる場合は例外とする。
- 分割は、domain concept、外部 integration、persistence、独立 algorithm、dependency、lifecycle、security boundary、test boundary 等、変更理由が異なる説明可能な境界で行う。関連する数値計算と不変条件は局所化し、pass-through module、単一用途の factory・interface・wrapper、行数だけを根拠にした review finding を作らない。
- Python の docstring とインラインコメントは英語で書く。C++ の説明コメントも英語を基本とし、数式、単位、不変条件、設計理由を説明する。各モジュールの冒頭で責務と隣接モジュールとの境界を示す。
- README は公開入口、`docs/README.md` は詳細文書の索引とする。公開文書・画面・CLI は英語を基本にし、日本語の文書は `docs/ja/` に置く。日英の相互リンク、数式・条件・根拠・限界、生成レポートの一致を検査する。文書を追加・移動したら索引と参照元を同じ変更で更新する。
- 数式は GitHub が対応する `$...$` と `math` code block を使う。日本語と英字略語、数字、インラインコード、インライン数式の境界には半角スペースを入れる。ただし、句読点、括弧、自然な複合語との境界には不要。
- `examples/` は再生成可能な小規模計算例である。外部 data を追加する場合は、README に provider、source URL、取得手順、version、保存先、Git／再配布境界を記載する。

### 抽象化とモジュール境界のセルフレビュー

- 実装の追加・変更時には、既存の責務境界を `KEEP`、`MERGE`、`SPLIT` で再評価する。判定根拠は行数ではなく、domain concept、変更理由、依存方向、状態と lifecycle、不変条件、安全境界、test boundary とする。
- 型名と module 名は、実装が実際に保証する性質を表す。呼出側に検査を委ねている性質や、将来実現したい性質を名前で保証したように見せない。
- 抽象基底 class や interface は、複数の実装が現に存在する場合、または外部 integration、security、topology guard など独立に保つべき境界がある場合に置く。実装が一つしかなく、将来差し替える可能性だけが理由なら具体 class を使う。
- Class は、状態、lifecycle、不変条件、複数操作の整合性をまとめる場合に使う。状態を持たない一度限りの変換には、薄い wrapper class、factory、pass-through module を追加しない。
- CLI は引数解釈と直列化に限定し、数式、domain model、変形、最適化、PH 指標を埋め込まない。複数の実行器に同じ多段処理と状態遷移が現れた場合は、共有する lifecycle class へ集約する。
- 既存抽象を変更するときは、全 call site、test、文書を `rg` で確認する。未使用の interface、wrapper、関数、import は、利用箇所がないことを確認して削除する。
- 境界変更後は、CLI、CSV／JSON schema、数式、数値的不変条件を変更前後で比較する。意図しない変更を避け、浮動小数点の最下位桁だけが変わる場合も検証結果として区別する。
- 責務境界を変更した同じ作業で `docs/architecture.md` と `docs/module-guide.md` を更新し、実装されていない拡張点を存在する設計として説明しない。

## Local-only Context

- Local-onlyなAgent設定と外部から取得した非公開Contextは、このrepositoryの正本ではなく、tracked fileへ複写しない。Code、数理モデル、API、data schema、test、architecture文書を実装上の正本とする。
- Commit前にstaged diffを確認し、credential、個人の絶対path・識別子、勤務先・顧客情報、未承認のprivate materialを除外する。

## Cross-Agent workflow

- Codex は主実装 Agent、Claude Code は独立 reviewer、人間は最終意思決定者とする。
- Agent 間の一次資料は requirement、repository、Git diff、test 結果とする。
- Claude Code は `REVIEW.md` に従い、明示的に修正を依頼されない限り review 中に file を変更しない。
- Codex は finding を盲目的に採用せず、`VALID`、`PARTIALLY_VALID`、`INVALID` に分類し、成立する問題だけを修正する。
- `AGENTS.md`、`CLAUDE.md`、`REVIEW.md` は project 共通契約として Git 管理する。`CLAUDE.local.md`、`.claude/settings.local.json`、`.agent-handoff.md` は local-only とする。

## 検証

変更範囲に応じて次を実行する。

```sh
make format-check
make check-analysis
make check-dashboard DEFORMATION_DATA=examples/deformation ENERGY_FLOW_DATA=examples/scholtes-flow
git diff --check
```

生成物、仮想環境、cache、個人 path、秘密情報を Git へ追加しない。Commit と push は明示的に依頼された場合だけ行う。

## 可読性と日本語の推敲

C++ の数値計算、Python の解析、CLI と研究文書に適用する。数理上の保証範囲と既存の出力形式を保つ。

### コードと説明の照合

- エネルギー、勾配、等辺制約、離隔距離、PH の半径規約を、型名・変数名・テスト名と対応させる。数値的な監視を位相保存の証明と呼ばない。
- 関連する型、呼び出し元・呼び出し先、仕様、テストを確認してから、命名の不一致や不要な防御を指摘する。退化配置、非有限値、入力形状、外部ファイルへの検査は、不変条件を保証する実行箇所を確認してから評価する。
- 閾値、上限、retry、fallback の採用理由を推測でコメントへ補わない。根拠が見つからない理由は未確認事項として報告する。
- 名前、コメント、テスト名と実際の動作、複雑な式を毎回確認する。分岐、変数の寿命、責務分割、テストの準備と期待値は変更内容に応じて確認し、短い式やガード節を一律に展開しない。
- Formatter、lint、型検査で検出済みの内容を可読性の指摘として重ねない。レビューだけの依頼ではコードを変更せず、根拠と具体的な誤読・失敗の影響を示す。根拠不足は `Areas not verified`、好みだけの提案は任意事項へ分ける。

### 日本語の意味を保つ推敲

- 主張、条件、例外、否定の対象、数量、順序、比較対象、確実性を保つ。許可・能力・義務・保証、完了した変更・現在の動作・予定を言い換えで入れ替えない。
- 主体、原因、担当、数値、設計意図を資料にないまま補わない。曖昧な箇所は確定できる範囲だけ直し、確認事項は読者向け本文と分けて報告する。
- 技術説明の擬人化や抽象名詞は、実装で確認できる入力・処理・出力・条件へ直す。定着した専門語、数式、識別子、引用は保ち、単語の一律置換は行わない。
- 元の常体・敬体と指定された見出しを保つ。読点や文長の数値目標を強制せず、修飾関係が変わる読点と必要な対比を残す。理由、導出、例、制約を短文化のために削らない。
- 推敲後は原文・資料・diff を照合し、意味の追加・欠落、見出しや参照の破損がないか確認する。既存の表記・コメント規約を優先し、推敲だけを理由に実装や検証の保証範囲を変更しない。

参考は[可読性レビューの記事](https://qiita.com/ZHAOJIAYI/items/cac18ca08732455c0f7d)と [yomiyasu 2.5.0 の固定コミット](https://github.com/nanaism/yomiyasu/blob/8394e099486aaa2e28cf89992e46f5ebe5ed839d/skills/yomiyasu/SKILL.md)。外部スキルの全文・スクリプト・権限設定は導入せず、このプロジェクトに必要な判断基準を記載した。参照先の更新は差分を確認してから採用する。

### 応答終了前の自己レビュー hook

Codex の `.codex/hooks.json` と Claude Code の `.claude/settings.json` は、`Stop` で `scripts/agent_review_stop.py` を実行する。最初の終了要求で同じセッションに可読性と日本語推敲の確認を要求し、`stop_hook_active` が真の継続では再要求しない。対象はその依頼で自分が変更した箇所と最終回答案に限定する。

これは既存の規則を再確認するための hook であり、独立レビューや意味保持の自動判定ではない。yomiyasu の upstream 検査スクリプトは実行しない。ファイルの一括読取・自動書換え・会話ログ保存・別 Agent の起動・外部送信を行わず、既存の Git hook と検証を維持する。

Codex は新規・変更した hook の信頼確認を必要とする。設定後は対象プロジェクトを開き直し、`/hooks` または Settings > Hooks で定義を確認して有効化する。信頼確認前は設定済みでも実行されない。Claude Code もセッションを開き直して `/hooks` で登録を確認する。

## 仕様の理解と階層化した説明

- 非自明な変更の前に、目的、対象外、期待する挙動、失敗条件、完了条件を既存の仕様・Issue・作業記録に整理する。既存資料で判断できる事項は調べて進め、結果を左右する未決事項だけを推奨案と影響を添えて確認する。
- 説明の導線は [文書索引](docs/README.md) → [実装構成](docs/architecture.md)・関連する数理文書 → [出力データ](docs/data-analysis.md)・対応するコードと検証 とする。変更の要点から入り、必要な判断だけを掘り下げられるようにする。正本の詳細を別文書へ複製しない。
- 主要な設計判断には見出しまたは識別子を付け、採用理由、代替案、成立条件、採用しない場合の影響を、仕様・コード・テストの根拠と結び付ける。定義域、仮定、離散化、制約、C++ と Python の境界、有限精度の観測と数学的保証の違いを追跡し、未確認の理由を創作しない。
- 計画には対象ファイルと検証方法を示す。実装後は計画との差、検証結果、未確認事項を照合し、説明と実装を同じ変更で整合させる。人間が仕様・理由・限界を説明できるよう補助し、理解が未確認ならその状態を保つ。
- 軽微な修正は短い説明で済ませる。長大な計画、HTML、固定回数のレビュー、新しい文書階層を一律に増やさない。独立レビュー、権限、公開、commit の既存条件を維持し、追加 Agent や外部スキルを自動導入しない。

参考: [仕様の理解を保つ AI 開発手法](https://zenn.dev/avaintelligence/articles/dont-outsource-understanding-to-ai)。説明の導線と確認項目は、このリポジトリ向けの運用である。

## Web UI の選定と運用境界

対話的な Web UI は React・TypeScript と明示的な API 契約を基本とし、Streamlit を新規 UI の既定にしない。
試作や可視化の手軽さだけを理由に選ばず、既存構成、利用者の操作、状態、図と表、失敗時の挙動、検証・配備方法を比較する。
API・必要な永続化の設計を仕様と文書へ接続し、不要な DB やクラウドを追加しない。
実装時は Modern Web Guidance、型検査、API 契約検査、build、実ブラウザーでの操作と表示の確認を行う。

ローカル画面の仕様・API・起動・検証は [Web ダッシュボード](docs/web-dashboard.md) を正本とする。数値計算と CSV／JSON の形式、既存の数学的な注意書きと PH 追跡を保持する。外部ホスティングの設定は追加しない。

## データ処理の変更

取得・変換・保存を変更する場合は [データ処理の実践手順](docs/data-engineering-practice.md) を確認する。対象の入力版・粒度・キー、再実行、部分失敗、完成結果の読取り、復旧判定を既存契約に照合し、一時領域の合成入力で検証する。実データや外部 API での実運用と自動テストを区別し、既存の公開・費用・commit 条件を維持する。
