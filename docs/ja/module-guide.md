# モジュール責務

[English](../module-guide.md) · [日本語の文書一覧](index.md)

この文書は、コードを読み始める場所と責務の境界を示す。処理全体の流れは [実装アーキテクチャ](architecture.md)、数式は [Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md)、[Fukuhara 型](fukuhara-type-energy.md)、[最適化](manifold-optimization.md)、[PH 指標](persistence-metrics.md) を参照。

## 全体構成

主要な手書きコードと、その依存方向を追うための入口を次に示す。`examples/` は再生成可能な結果、`output/` と `.build/` は Git 管理しない生成物である。

```text
.
├── numerics/
│   ├── cli/                           # C++ 実行入口と CSV 出力
│   │   ├── knot-energy-flow.cpp
│   │   ├── knot-deformation.cpp
│   │   ├── knot-resample-polygon.cpp
│   │   ├── knot-shape-distance.cpp
│   │   └── sample-circle.cpp
│   ├── knot_energy_flow/              # PH に依存しない数値計算ライブラリ
│   │   ├── types.hpp
│   │   ├── build_info.hpp
│   │   ├── closed_polygon.{hpp,cpp}
│   │   ├── geometry.{hpp,cpp}
│   │   ├── knot_curve.{hpp,cpp}
│   │   ├── curve_sampling.{hpp,cpp}
│   │   ├── lattice_knot.{hpp,cpp}
│   │   ├── grid_diagram.{hpp,cpp}
│   │   ├── polygon_io.{hpp,cpp}
│   │   ├── linear_deformation.{hpp,cpp}
│   │   ├── differentiable_energy.hpp
│   │   ├── scholtes_mobius_energy.{hpp,cpp}
│   │   ├── fukuhara_energy.{hpp,cpp}
│   │   ├── polygon_manifold.{hpp,cpp}
│   │   ├── topology_guard.{hpp,cpp}
│   │   ├── optimizer.{hpp,cpp}
│   │   ├── projected_gradient_descent.{hpp,cpp}
│   │   ├── conjugate_gradient.{hpp,cpp}
│   │   ├── simulated_annealing.{hpp,cpp}
│   │   ├── shape_distance.{hpp,cpp}
│   │   └── experiment.{hpp,cpp}
│   └── checks/                         # C++ 数値不変条件の独立検査
│       ├── geometry-check.cpp
│       ├── knot-energy-check.cpp
│       └── knot-input-check.cpp
├── analysis/                           # PH 計算、時系列集計、静的成果物
│   ├── compute_pd.py
│   ├── frame_persistence.py
│   ├── persistence_metrics.py
│   ├── persistence_series.py
│   ├── result_tables.py
│   ├── knot_geometry.py
│   ├── initial_shape.py
│   ├── energy_flow_config.py
│   ├── energy_flow_run.py
│   ├── native_provenance.py
│   ├── run_knot_energy_flow.py
│   ├── run_knot_deformation.py
│   ├── run_multistart_experiment.py
│   ├── run_numerical_study.py
│   ├── generate_multistart_report.py
│   ├── energy_flow_animation.py
│   └── generate_repository_report.py
├── dashboard/                          # 保存済みデータだけを読むローカル表示
│   ├── app.py
│   ├── data_access.py
│   ├── common_figures.py
│   ├── deformation_figures.py
│   ├── history_figures.py
│   └── deformation_views.py
├── frontend/                          # React・TypeScript の画面と Plotly 操作
├── examples/                           # 再生成可能な小規模計算例
├── docs/                               # 数式、出典、設計、実行方法
├── scripts/                            # 環境構築、整形、回帰検査、文書図の生成
├── Makefile                            # 開発・再現コマンドの入口
└── pyproject.toml                      # Python 依存関係と tool 設定
```

実行時の依存は `numerics/cli` から `numerics/knot_energy_flow`、Python 実行器から C++ の CSV と `frame_persistence.py`、表示層から保存済み CSV／JSON への一方向を基本とする。`dashboard/` から数値計算や HomCloud を起動しない。

## C++ 数値計算

`numerics/knot_energy_flow/` は、目的関数、制約、最適化、型保存の監視を独立に検査できるよう分けている。

| モジュール | 責務 | 担当しないこと |
| --- | --- | --- |
| `types.hpp` | Eigen を使うベクトル型と配列型の共通定義 | 幾何計算、状態管理 |
| `build_info.hpp` | 各 CLI に共通する C++ ビルド情報の JSON 出力 | 実験メタデータの統括 |
| `differentiable_energy.hpp` | エネルギー値と周囲勾配の抽象インターフェース | 制約射影、更新の採否 |
| `scholtes_mobius_energy.*` | Scholtes の離散 Möbius エネルギーと辺座標勾配 | 等辺制約、直線探索 |
| `fukuhara_energy.*` | Fukuhara 型目的関数と辺座標勾配 | 等辺制約、直線探索 |
| `knot_curve.*` | 組み込み媒介曲線と一般のトーラス結び目の点評価 | 標本化、結び目型の認証 |
| `curve_sampling.*` | 媒介変数または近似弧長による閉多角形の標本化 | 曲線式、等辺化 |
| `lattice_knot.*` | 修論実験の格子頂点列と単位格子辺の不変条件 | 最適化、媒介曲線の標本化 |
| `grid_diagram.*` | Grid notation の検証と 3 次元単位格子閉路への変換 | 結び目型の再認証、最適化 |
| `polygon_io.*` | 巡回順の頂点列を読み、構文と点数を検査 | 頂点順序の推定、等辺化 |
| `geometry.*` | 線分間距離 | 多角形全体の状態管理 |
| `closed_polygon.*` | 頂点・辺表現、全長、辺長誤差、辺の巡回順序に基づく離隔距離 | 探索方向の決定 |
| `shape_distance.*` | 等弧長対応と Kabsch 回転による形状間距離 | PH、最適化、鏡映同一視 |
| `linear_deformation.*` | 正の行列式をもつ線形変形と全長正規化 | CLI、PH、直列化 |
| `polygon_manifold.*` | 接空間への射影、局所レトラクション、初期等辺化 | 目的関数、位相的な採否 |
| `topology_guard.*` | 非隣接辺間距離と補間中の離隔下界 | 入力の結び目型同定 |
| `optimizer.*` | 最適化法の共通設定、診断量、安全な候補検査、具体実装の生成 | 個別の探索方向、実験の保存 |
| `projected_gradient_descent.*` | 負の射影勾配、単純減少 backtracking、固定刻み | 共役方向、確率的提案 |
| `conjugate_gradient.*` | PR+ 方向、射影ベクトル輸送、Armijo 直線探索 | 温度と乱数状態 |
| `simulated_annealing.*` | 接空間上の確率的提案、Metropolis 採否、冷却 | 勾配による探索方向 |
| `experiment.*` | 最大反復、終了理由、保存時刻、CSV 出力の統括 | 数値公式の実装 |

`numerics/cli/` の実行入口は次のとおり。

| ファイル | 役割 |
| --- | --- |
| `knot-energy-flow.cpp` | エネルギー変形の CLI |
| `knot-deformation.cpp` | 可逆変形の引数解釈と CSV 出力 |
| `knot-resample-polygon.cpp` | PH 用の等弧長点群を標準入出力で変換 |
| `knot-shape-distance.cpp` | 二つの頂点列の形状間距離を CSV 出力 |
| `sample-circle.cpp` | PH の半径規約を確認する最小点群の生成 |

`numerics/checks/` は C++ ライブラリを別の入口から検査する。

| ファイル | 役割 |
| --- | --- |
| `knot-energy-check.cpp` | 勾配、制約、離隔距離の数値検査 |
| `geometry-check.cpp` | ほぼ平行、共線、接触、交差棄却の敵対的検査 |
| `knot-input-check.cpp` | 格子入力、grid diagram、辺細分の不変条件検査 |

## Python 解析

| モジュール | 責務 | 境界 |
| --- | --- | --- |
| `compute_pd.py` | 1 個の点群を必要に応じて内在アフィン包へ等長変換し、HomCloud の 1 次 PH を計算 | 複数フレームの統括はしない |
| `persistence_metrics.py` | 1 個の図の要約と基準図からの距離 | PH 自体は計算しない |
| `result_tables.py` | CSV の列順と空図の配列形状を統一 | 指標の意味は定義しない |
| `knot_geometry.py` | C++ と独立に非隣接辺間距離を再計算 | 最適化はしない |
| `initial_shape.py` | 入力指定、辺細分係数、C++ 引数、由来情報 | 実験設定、PH 計算 |
| `energy_flow_config.py` | エネルギー名、出典、実験設定の検証 | 入力指定、PH 実行 |
| `frame_persistence.py` | 1 フレームの点群保存と HomCloud subprocess 境界 | 時系列の集計、実験設定 |
| `persistence_series.py` | frame 0 を基準とする PH 指標と有限対の時系列化 | HomCloud の内部処理、実験固有の幾何量 |
| `energy_flow_run.py` | 1 個の初期形状について C++、幾何照合、PH、集計を接続 | 複数入力の選択はしない |
| `native_provenance.py` | Git、platform、C++ CLI のビルド情報を収集 | 数値計算とデータ保存 |
| `run_knot_energy_flow.py` | 複数の初期形状と共通メタデータを統括 | 数値公式は持たない |
| `run_knot_deformation.py` | 可逆変形の生成、PH、集計を統括 | エネルギー降下は扱わない |
| `run_multistart_experiment.py` | アンビエント・イソトピーで結ばれた初期値の生成、既存エネルギー降下の反復実行、終端比較を統括 | エネルギー、制約、PH の数式は再実装しない |
| `run_numerical_study.py` | 頂点数と最適化法の条件生成、終端形状・PH の比較表 | 数値幾何と最適化を再実装しない |
| `generate_multistart_report.py` | 保存済み multi-start データから比較 SVG と要約を生成 | 数値実験と PH を再実行しない |
| `energy_flow_animation.py` | 1 試行の形状、PH、エネルギー履歴を同期した GIF と MP4 | データ読込、数値実験、PH を実行しない |
| `generate_repository_report.py` | 保存済みデータの読み込み、共通の図と動画、日英の数値レポートと README の要約の生成 | 数値実験と PH を再実行しない |

## 表示と検査

`dashboard/` は保存済みデータだけを読む。`data_access.py` が入出力境界、`common_figures.py` が共通図、`deformation_figures.py` が形状と PH の同期表示、`history_figures.py` が時系列図、`deformation_views.py` が画面単位の構成、`app.py` が FastAPI の入口を担当する。

`scripts/` には、検査、環境構築、文書生成のスクリプトがある。`check-analysis.py` は C++ と Python の連携、`check-energy-variants.py` は追加のエネルギーと一般入力、`check-dashboard.py` は画面の基本動作、`check-markdown-math.py` は GitHub 向けの数式表記を検査する。`check-module-size.py` が報告するモジュールの行数は、設計を見直す際の参考にする。`render-doc-figures.sh` は `docs/figures/` の TikZ ファイルを GitHub で表示する SVG に変換する。

## 変更時の判断

- 数式や目的関数を変えるならエネルギーモジュール。
- 制約集合や射影を変えるなら多様体モジュール。
- 探索方向や受理条件を変えるなら最適化モジュール。
- 自己交差の安全条件を変えるなら型保存モジュール。
- 保存列を変えるなら実験、解析、表示、文書を同じ変更で更新する。

この境界を越える変更が増えた場合は、新しい抽象クラスを先に作るのではなく、二つ目の具体的な実装が必要になった時点で共通部分を切り出す。

HTTP と UI の責務は[ローカル Web ダッシュボード](web-dashboard.md#責務と依存方向)を参照。
