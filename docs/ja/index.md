# 文書一覧

[English](../README.md) · [日本語の概要](README.md)

このページは詳細文書の索引である。プロジェクト全体は「初期形状を作る → エネルギーを下げる → 自己交差を監視する → 各時刻の点群 PH を計算する → 変形と PH を比較する」という流れになっている。[実装アーキテクチャ](architecture.md) に処理の図を置いた。

## 初めて読む

1. [プロジェクト README](README.md) で目的、動画の読み方、保証範囲を見る。
2. [数値計算の比較](numerical-results.md) で同梱例の条件と結果を見る。
3. 数式や出典が必要になったら [技術サーベイ](technical-survey.md) から各定義へ進む。
4. 手元で動かすときは [セットアップと実行](getting-started.md) を使う。

[8 の字結び目の追試](figure-eight-stopping.md)では、上限まで計算した試行と、次のステップを受理できずに止まった試行を分けて比較した。

研究の中心的な問い、既存例から追加比較への説明順、作業状態と完了条件は [研究の主題と検証計画](research-plan.md) を参照する。

## 数理モデルと指標

- [Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md): 原論文の定義、実装式、適用範囲。
- [Fukuhara 型エネルギー](fukuhara-type-energy.md): 出典、目的関数、勾配、尺度の規約。
- [閉等辺多角形上の最適化](manifold-optimization.md): 配置空間、接空間、レトラクション、3 種類の最適化法、型保存の監視。
- [PH 指標](persistence-metrics.md): パーシステンスエントロピー、総パーシステンス、Bottleneck 距離、Wasserstein 対応コストの定義と出典。

## 再現して動かす

- [セットアップと実行](getting-started.md): 環境構築、検査、計算、ローカル画面の起動。
- [初期形状の入力](input-data.md): 格子結び目、grid diagram、媒介曲線、一般のトーラス結び目、任意の頂点列。
- [同梱データ](examples.md): 小規模データの条件と再生成方法。

## 実装と出力を調べる

- [実装アーキテクチャ](architecture.md): C++、Python、表示層の境界とデータの流れ。
- [モジュール責務](module-guide.md): 各ソースファイルが担当する処理と、担当しない処理。
- [出力データ](data-analysis.md): CSV と JSON の構成、列の意味、図の読み方。

## 背景と開発の経緯

- [これまでの開発](project-history.md): 現在までに行った主な設計変更の要約。

定義や出典は、それぞれのモデル・指標文書に置く。ファイル構成はモジュール責務、入出力形式は出力データへ集約し、同じ説明を複数の文書へ重複させない。

- [ローカル Web ダッシュボード](web-dashboard.md)：画面、API、保存先、起動と検証。

## データ処理の実践

[保存・再実行・復旧の手順](data-engineering-practice.md)から、対象の契約と合成入力による検証へ進む。

[開発への参加](contributing.md)

[作業指針](AGENTS.md)・[レビューの確認項目](REVIEW.md)・[Claude Code のレビュー手順](CLAUDE.md)
