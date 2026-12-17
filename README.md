# Numerical Knot Energy and Persistence

[![CI](https://github.com/suzukit577/numerical-knot-energy-and-persistence-public/actions/workflows/ci.yml/badge.svg)](https://github.com/suzukit577/numerical-knot-energy-and-persistence-public/actions/workflows/ci.yml)

[日本語で読む](#日本語) · [Numerical results](docs/numerical-results.md) · [Run locally](#run-locally)

**Does a larger drop in knot energy mean a larger change in the persistence diagram?** This experiment tracks a polygonal knot as it deforms. It measures both the energy of the polygon and how long loops persist as balls around its vertices grow. The second measurement comes from one-dimensional persistent homology (PH).

[![A trefoil deforms alongside its persistence diagram and energy history](docs/assets/energy-ph-evolution.gif)](docs/assets/energy-ph-evolution.mp4)

The animation starts with a 34-vertex lattice trefoil. The blue curve shows the current shape and the dashed gray curve shows the initial shape. Each point in the upper-right diagram represents a loop. Points farther from the diagonal represent loops that persist over a wider range of radii. The lower-right plot tracks energy relative to its initial value.

This run uses a [Fukuhara-type energy](docs/fukuhara-type-energy.md) with exponent $a=3$. It stops when the projected gradient norm reaches $0.1$ or less. That stopping rule alone cannot establish that the final shape minimizes the energy.

## What changed in three examples?

A separate comparison used [Scholtes’ discrete Möbius energy](docs/scholtes-mobius-energy.md), 32 vertices, unit total length and 16 accepted steps for each knot. The [bottleneck distance](docs/persistence-metrics.md) measures the change between the initial and final persistence diagrams.

| Knot | Energy decrease | Bottleneck distance |
| --- | ---: | ---: |
| Trefoil | 6.97% | 0.00464 |
| Figure-eight | 39.03% | 0.01216 |
| Cinquefoil | 23.16% | 0.01516 |

The figure-eight had the largest relative drop in energy, while the cinquefoil had the largest shift in its persistence diagram. These three runs alone cannot establish a general relationship between the two measurements.

## How the experiment works

1. Start with a closed polygon. For steepest descent, the C++20 solver projects the energy gradient onto the tangent space of the constraints and restores edge lengths and closure after a trial step.
2. For each accepted step, check a numerical lower bound on the separation of nonadjacent edges throughout the update. A positive bound passes the no-crossing check.
3. At each saved frame, Python computes PH from the vertex positions. Compare the resulting diagrams across time, initial shapes and discretizations.

The computations use double precision. The separation check provides numerical evidence only. It gives no formal certificate of knot type, and point-cloud PH cannot identify knot type on its own.

## Run locally

To explore the bundled examples, install Python 3.11 or later, [uv](https://docs.astral.sh/uv/), Make, Node.js 22.12 or later and npm. From the repository root, run `make dashboard` and open [the local dashboard](http://127.0.0.1:8501). Use the slider to compare frames. No API key or new simulation is required.

To run the numerical experiments, use a Git clone and a C++20 compiler. Run `make python-setup numerics`, then `make check-analysis` and `make knot-energy-flow`. Results go to `output/analysis/`. The [setup guide](docs/getting-started.md), [optimization details](docs/manifold-optimization.md) and [output formats](docs/data-analysis.md) are in Japanese.

## Data and license

The [bundled runs](examples/README.md) use this implementation. The trefoil and figure-eight lattice coordinates come from the author’s research. Four more lattice inputs are derived from grid diagrams in [database-knotinfo 2026.12.7](https://pypi.org/project/database-knotinfo/2026.12.7/), whose distribution includes GPLv3. See [input sources and conversion](docs/input-data.md) for details.

The author’s code and other original material are available under the [GNU GPL v3.0 or later](LICENSE) unless otherwise specified. External data and dependencies retain their own terms. [Citation information](CITATION.cff).

## 日本語

> 結び目をほどかずに形だけを変えたとき、自己反発エネルギーと「穴の見え方」はどう動くのか

[冒頭のアニメーションを見る](#numerical-knot-energy-and-persistence) · [動画を開く](docs/assets/energy-ph-evolution.mp4)

この動画は、34 頂点の格子三葉結び目を出発点に、指数 $a=3$ の Fukuhara 型エネルギーを下げながら形状と点群 PH を同時に追った例である。射影勾配ノルムが $0.1$ 以下になるまで計算し、最初と最後のフレームを長めに止めている。冒頭の画像を選ぶと、GitHub 上で H.264 MP4 を再生できる。

### 動画の読み方

- 左の青い実線が現在形状、灰色の破線が変形前の形状である。フレーム 0 では両者が重なる。
- 右上の各点は、頂点点群を半径 $r$ の球で太らせたときに現れる 1 次元の穴を表す。対角線から遠い点ほど、その穴が長い半径区間で残る。
- 右下は初期エネルギーを 1 とした履歴である。薄い線は全履歴、水色の線は現在までの履歴を表す。

| 動画中の表示 | 意味 |
| --- | --- |
| `ENERGY · NOW / START` | 現在と変形前のエネルギー |
| `ENERGY DROP FROM START` | 初期値からのエネルギー減少率 |
| `PH SHIFT FROM START` | 現在とフレーム 0 の図で点を最適に対応させたときの最大ずれ（Bottleneck 距離）。0 なら同じ図 |
| `NO-CROSSING MARGIN` | 直前の更新経路で非隣接辺が交差しないための数値的な下界。正なら、この十分条件を通過した |

この動画の計算は固定したステップ数で打ち切らず、射影勾配ノルムが指定した閾値へ達するまで追跡する。終端形状はこの条件で得た数値的な停留点であり、局所または大域的なミニマイザーとはみなしていない。後段の小規模な比較表は、条件をそろえるため固定 16 受理ステップで計算している。

このリポジトリは、折れ線結び目の数値変形と点群のパーシステントホモロジー（persistent homology; PH）を一緒に眺めるための個人的な計算実験である。C++ でエネルギーと制約付き最適化を計算し、Python で PH、統計量、図、動画を作る。

## 実験の流れ

このリポジトリで試したいことは、「結び目をほどかないよう監視しながら形を滑らかにし、その途中で点群の穴の見え方がどう変わるかを測る」ことである。処理は次の順に分けている。

1. 格子結び目、grid diagram、媒介曲線などから閉多角形を作る。
2. C++ で辺長と閉路条件を保ちながらエネルギーを下げる。
3. 更新の途中も自己交差しないための離隔下界を調べ、形状と診断量を保存する。
4. Python で各保存時刻の頂点点群から PH を計算し、形状、エネルギー、PH の時間変化を並べる。

![入力からエネルギー変形、PH、可視化までの流れ](docs/assets/data-flow.svg)

PH は結び目型の判定器ではない。同じ結び目型でも形が違えば図は変わり、エネルギーが下がっても PH の要約値が単調に動くとは限らない。そのずれも含めて眺めるのが、この計算の狙いである。

![エネルギー降下とパーシステンス図の変化](docs/assets/energy-ph-comparison.svg)

### 同梱例で見えたこと

32 頂点、16 受理ステップの小規模例では、Scholtes エネルギーは三葉結び目で 6.97%、8 の字結び目で 39.03%、五葉結び目で 23.16% 下がった。一方、初期 PH 図から終端 PH 図までの Bottleneck 距離は、それぞれ 0.00464、0.01216、0.01516 だった。

この三例だけでも、エネルギー変化が最大だった 8 の字結び目と、PH 図の移動が最大だった五葉結び目は一致しない。有限計算から一般則は引き出せないが、「エネルギーを下げること」と「点群の穴の見え方が変わること」を別々に測る理由はここにある。条件と全数値は [数値計算の比較](docs/numerical-results.md) に掲載している。

研究全体の説明順、比較条件、次の作業と完了条件は [研究の主題と検証計画](docs/research-plan.md) にまとめている。既存例の観察を、初期値と数値条件への依存の検証へつなぐ。

## 試せる実験

### 1. 結び目を監視しながらエネルギーを下げる

全長 1 の等辺閉多角形上で、辺長と閉路条件を同時に回復する局所レトラクションを使う。受理する更新ごとに自己交差を避ける十分条件を検査し、形状、エネルギー、射影勾配ノルム、離隔下界、PH を保存する。

最急降下法、非線形共役勾配法、焼きなまし法を同じ制約処理の上で比較できる。固定刻みは過去実装との比較用に残している。

### 2. 初期形状を変えて終点を比べる

正の行列式をもつ線形写像で、一つの結び目から互いにアンビエント・イソトピックな初期形状を作る。それぞれに同じエネルギー降下を適用し、終端エネルギーのばらつき、終端 PH 図間の距離、最小離隔下界を比較する。

<!-- generated:multistart:start -->
同梱した三初期値の比較では、8 の字結び目の終端エネルギーの相対幅は 4.492% だった。添字差 3 以上の辺対に限った最小距離が最も小さい試行は `figure-eight-start-00` で、その値は 1.82e-05 だった。終端で全非隣接辺対のうち最小距離を与えたのは辺 7 と 24（巡回添字差 15）である。これらは有限反復の終了状態であり、異なる局所最小値を見つけた証拠ではない。特に、頂点対エネルギーは辺の内部同士を直接反発させないため、勾配、最小距離を与えた辺対、棄却理由を併せて読む。
<!-- generated:multistart:end -->

![複数初期値からのエネルギー・PH・離隔下界](docs/assets/multistart-comparison.svg)

### 3. 離散化と最適化法を比べる

頂点数と最適化法の直積を実行し、終端形状を Procrustes RMS 距離で比較する。PH に渡す等弧長標本数は最適化の頂点数とは独立に固定できるため、離散化の影響と PH の標本数の影響を分けて調べられる。

数値表と計算条件は [数値計算の比較](docs/numerical-results.md)、最適化の式と停止条件は [閉等辺多角形上の最適化](docs/manifold-optimization.md) にまとめている。

## 手元で眺める

同梱データだけなら、エネルギー計算や PH の再計算をせずにローカル画面を開ける。Python 3.11 以上、[uv](https://docs.astral.sh/uv/)、`make`、Node.js 22.12 以上、npm を用意する。

```sh
make dashboard
```

`http://127.0.0.1:8501` を開き、スライダーまたは再生ボタンで時間を動かす。

![ローカル画面で同時表示した変形とパーシステンス図](docs/assets/dashboard-overview.png)

サーバーは `127.0.0.1` だけで待ち受ける。外部へホスティングせず、外部 API キーも使わない。

## 計算を再生成する

数値計算には Python 3.11 以上、uv、`make`、C++20 対応コンパイラ、Git が必要になる。実験結果にコミット ID と作業ツリーの変更の有無を記録するため、Git でクローンしたディレクトリで実行する。依存関係はプロジェクト内の `.venv/`、`.native-env/`、`.cache/` に置く。

```sh
make python-setup numerics
make check-analysis

make knot-deformation
make knot-energy-flow
make multistart
make numerical-study
```

結果は `output/analysis/` に保存される。既定例は、修士論文の数値実験で使った三葉結び目の 34 頂点格子と 8 の字結び目の 44 頂点格子に加え、五葉、七葉と $T(3, 4)$ の媒介曲線を含む。

入力は自明結び目、grid diagram、トーラス結び目、格子結び目、巡回順に並べた任意の閉多角形へ差し替えられる。組み込みの grid diagram は $5_2, 6_1, 6_2, 6_3$ で、トーラス結び目は互いに素な整数 $p, q$ から $T(p, q)$ を生成する。格子入力は同じ折れ線像を保ったまま辺を細分できる。

環境構築とコマンドは [セットアップと実行](docs/getting-started.md)、入力形式は [初期形状の入力](docs/input-data.md)、CSV と JSON の列は [出力データ](docs/data-analysis.md) を参照。

## 数理モデル

| 対象 | この実装での位置づけ | 定義と出典 |
| --- | --- | --- |
| Scholtes 離散 Möbius エネルギー | 原論文の式 (2) による等辺多角形上の離散化。既定の目的関数 | [Scholtes の離散 Möbius エネルギー](docs/scholtes-mobius-energy.md) |
| Fukuhara 型エネルギー | 公開された多角形結び目エネルギーに基づく逆べき頂点対和。比較用 | [Fukuhara 型エネルギー](docs/fukuhara-type-energy.md) |
| 閉等辺制約 | 接空間射影と局所レトラクション | [閉等辺多角形上の最適化](docs/manifold-optimization.md) |
| 1 次 PH と距離 | HomCloud、Persistence Entropy、Bottleneck 距離、Wasserstein 対応コスト | [PH 指標の定義と出典](docs/persistence-metrics.md) |

既知の定義、文献に基づく実装、このプロジェクト固有の数値規約は [技術サーベイ](docs/technical-survey.md) で区別している。

## 数値的に確認すること、主張しないこと

同梱した最急降下法の小規模例では、すべての受理ステップについて目的関数の減少、辺長制約、正の離隔下界を確認している。CI では数値回帰検査に加え、Python 依存関係の既知脆弱性、Python の静的所見、C++ のメモリ安全性と未定義動作を検査する。

一方、このリポジトリは次を主張しない。

- 大域最小元や局所最小元への収束
- 頂点数を増やしたときの連続エネルギーへの収束
- 区間演算による結び目型保存の形式認証
- 点群 PH による結び目型の同定
- エネルギーと PH 指標の一般的な単調関係

計算結果は有限標本と倍精度浮動小数点による数値的観察である。初期値の結び目型ラベルも、独立した結び目判定器による機械認証ではない。

## このプロジェクトの背景

修士課程で取り組んだ研究と公開済みの定式化を出発点に、入力、エネルギー、最適化、PH 解析、可視化を比較できる形へ再構成した個人プロジェクトである。[公開テクニカルレポート](https://www.math.sci.hokudai.ac.jp/~wakate/mcyr/2024/pdf/suzuki_takumi.pdf) の数値実験と当時の C 実装も著者本人による。

現在の数値計算コードは C++20 で書き直し、三葉結び目と 8 の字結び目の格子初期値だけは当時の頂点列と照合して収録した。修士論文や現在の研究ノートに含まれる理論的成果は公開対象外であり、現在および過去の所属組織とも関係がない。

## 技術スタック

| 層 | 技術 |
| --- | --- |
| 数値幾何・制約付き最適化 | C++20、Eigen |
| PH・統計量 | Python 3.11、HomCloud、persim |
| 図・動画 | Matplotlib、ImageIO、H.264 |
| 文書図 | TikZ、Tectonic、pdftocairo |
| ローカル可視化 | React・TypeScript、FastAPI、Plotly |
| 環境・品質・安全性 | uv、Ruff、clang-format、shfmt、pre-commit、pip-audit、Bandit、ASan/UBSan、GitHub Actions |

## リポジトリ案内

```text
.
├── numerics/
│   ├── cli/                # C++ コマンドの入口
│   ├── knot_energy_flow/   # 数値幾何、エネルギー、制約、最適化、型監視
│   └── checks/             # C++ の数値検査
├── analysis/               # フレーム別 PH、統計量、比較表、静的レポート
├── dashboard/              # 保存済み結果を読むローカル画面
├── examples/               # 再生成可能な小規模計算例
├── docs/                   # 数式、出典、設計、TikZ 図、実行方法
└── scripts/                # 環境構築、整形、検査、文書図の生成
```

[文書一覧](docs/README.md) は目的別の入口、[モジュール責務](docs/module-guide.md) はファイル単位の案内になっている。

## データとライセンス

[同梱例](examples/README.md)は本実装で計算した変形過程と PH の結果である。三葉結び目と 8 の字結び目には著者の格子頂点列を使う。別の初期値として、[database-knotinfo 2026.12.7](https://pypi.org/project/database-knotinfo/2026.12.7/) の格子座標 4 件をコードに収録した。配布版には GPL 第 3 版の全文が付属する。出典と座標への変換方法は[初期形状の入力](docs/input-data.md)に記載している。

コードと、このリポジトリで著者が作成したその他の内容は、個別に異なる条件を明記したものを除き、[GNU General Public License v3.0 or later](LICENSE) で公開する。依存ライブラリと外部データには、それぞれのライセンスと再配布条件が適用される。著者は Takumi Suzuki。引用情報は [`CITATION.cff`](CITATION.cff) に記載している。

Web 画面の仕様、API 契約、データ保存先と起動・検証手順は[ローカル Web ダッシュボード](docs/web-dashboard.md)に記載している。
