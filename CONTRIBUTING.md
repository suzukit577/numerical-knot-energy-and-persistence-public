# 開発への参加

ここでは、コードや文書を変更するときの基本方針をまとめる。環境構築は [セットアップと実行](docs/getting-started.md)、数値モデルは [Scholtes の離散 Möbius エネルギー](docs/scholtes-mobius-energy.md) と [Fukuhara 型エネルギー](docs/fukuhara-type-energy.md) を参照。

## 変更の原則

- 一つの変更では目的を明確にし、無関係な整形やリファクタリングを混ぜない。
- 公開されたモデル、実装上の規約、数値的観察を区別し、計算例を理論的結果として表現しない。
- 生成済みデータ、仮想環境、キャッシュ、ビルド成果物を Git へ追加しない。
- ダッシュボードは `127.0.0.1` だけで待ち受け、外部ホスティングの設定を追加しない。

## コード

- 独自の数値幾何と最適化は C++20、PH 計算・集計・可視化は Python で実装する。
- データ読込、数値幾何、アルゴリズム、可視化、実行制御など、別々に変更される処理はモジュールも分ける。
- モジュール境界と行数の判断は [AGENTS.md](AGENTS.md) を正規の共通契約とする。行数は複雑性を調べる弱い signal にとどめ、変更理由、依存方向、状態、テスト境界が異なる場合だけ分割を検討する。
- 状態や不変条件をまとめる必要がある処理にはクラスを使う。一度しか使わない単純な処理までクラスにはしない。
- 型名は実装が保証する性質に合わせる。実装が一つしかない拡張点には、将来用途だけを理由とする抽象基底クラスを置かない。
- CLI は引数解釈と直列化に限定し、数式と domain logic は検査可能なモジュールへ置く。複数の実行器に同じ状態遷移が現れた場合は、共通の lifecycle として集約する。
- 責務境界を変える前後に `KEEP`、`MERGE`、`SPLIT` を再評価し、対応する `docs/architecture.md` と `docs/module-guide.md` を同じ変更で更新する。
- docstring とインラインコメントは日本語で書く。コードの読み上げではなく、数式の規約、単位、不変条件、設計判断、安全性の前提、外部ツールとの受け渡しを説明する。
- 各モジュールの冒頭で、そのファイルが担当する処理と、隣接モジュールとの境界を示す。

## 文書

- `README.md` は初見の読者向けの概要、`docs/README.md` は詳細文書の索引とする。
- 既存研究との関係は `docs/technical-survey.md`、環境構築は `docs/getting-started.md`、モデルの定義と限界は各エネルギー文書、多様体最適化の理論は `docs/manifold-optimization.md`、データ仕様は `docs/data-analysis.md`、設計判断は `docs/architecture.md` に集約する。
- 文書を追加・改名・削除した場合は、索引と参照元を同じ変更で更新する。同じ説明を複数文書へ長く複製しない。
- GitHub 上で数式を表示する場合は、インライン数式を `$...$`、独立した数式を前後に空行を置いた `math` コードブロックで書く。[GitHub 公式の数式記法](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions) にない区切り記号は使わない。
- 日本語と英字略語、数字、インラインコード、インライン数式の境界には半角スペースを入れる。例は `PH を計算する`、`C++ で実装する`、`$N$ 個`。括弧と見出し内の自然な複合語は例外とする。
- インライン数式に接する読点と句点には ASCII の `,` と `.` を使い、その後に半角スペースを置く。たとえば `頂点を $v_i$, 辺を $e_i$ とする.` と書く。
- 数式記号を Unicode の見た目だけで書かず、本文中も `$\mathbb{R}^3$` のように LaTeX で表す。略語は文書内の初出で意味を示す。

## 検証

変更内容に応じて、次を実行する。

```sh
make format-check   # formatter、構文、モジュール行数
make check-analysis # C++ ビルドと PH 計算のスモークテスト
make check-dashboard DEFORMATION_DATA=... ENERGY_FLOW_DATA=...
```

初回に `make hooks-setup` を実行しておけば、コミット前にも同じformatter検査が走る。
