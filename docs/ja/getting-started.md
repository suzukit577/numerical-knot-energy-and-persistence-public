# セットアップと実行

[English](../getting-started.md) · [日本語の文書一覧](index.md)

ローカル環境を用意し、計算を実行して、結果を静的レポートまたはローカル画面で見るまでの手順をまとめる。数式は [Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md) と [Fukuhara 型エネルギー](fukuhara-type-energy.md)、任意入力の形式は [初期形状の入力](input-data.md)、生成されるファイルは [出力データ](data-analysis.md) を参照。

## 必要なもの

- Python 3.11 以上
- [uv](https://docs.astral.sh/uv/)
- `make`
- 数値計算を再実行する場合は C++20 対応コンパイラと Git
- [ダッシュボード](web-dashboard.md)を開く場合は Node.js 22.12 以上と npm

同梱例の表示だけなら[ダッシュボードの起動手順](#ダッシュボード)へ進む。計算を再実行する場合は Git でクローンした作業ツリーを使う。ソースだけを展開したディレクトリでは、実験の来歴として保存するコミット ID を取得できず、計算結果の保存処理が失敗する。未追跡のソースもビルドに含まれ得るため、追跡対象の変更または無視対象外の未追跡ファイルがあるときは `git_dirty` を真と記録する。

Python の仮想環境は `.venv/`、キャッシュは `.cache/`、Eigen と HomCloud のビルドに必要なライブラリは `.native-env/` に置く。初回実行時には Eigen 3.4.0 の公式アーカイブを取得し、事前に記録した SHA-256 と照合する。macOS では GMP と MPFR もプロジェクト内にビルドする。システム全体の Python やシェル設定には手を加えない。

文書中の TikZ 図を再生成する場合だけ、Tectonic と `pdftocairo` も使う。両コマンドを用意して `make docs-figures` を実行すると、`docs/figures/` の TikZ ファイルから `docs/assets/` の SVG を更新できる。通常の数値計算には不要である。

## 最初の構築

```sh
make python-setup numerics
make check-analysis
```

`make check-analysis` では、次の項目をまとめて検査する。

- C++ 生成器と Eigen を使った 2 種類のエネルギー勾配
- 三葉 34 頂点、8 の字 44 頂点、4 種類の grid diagram 初期値
- 閉等辺多角形の接空間射影、局所レトラクション、初期等辺化
- エネルギー減少、辺長誤差、非隣接辺の離隔下界
- 一般のトーラス結び目、grid diagram、名前付き外部頂点列の処理
- アンビエント・イソトピーで結ばれた複数初期値からの Scholtes エネルギー降下と終端 PH 図間距離
- HomCloud によるフレーム別 PH
- $\mathbb{R}^3$ 内の平面円を内在 2 次元へ等長変換した PH
- 円周上 3 点の既知の 1 次対と半径規約
- 射影勾配ノルムによる停止、最大反復到達、終端理由の保存
- 剛体運動、巡回始点、向きを除いた形状間距離

## 組み込み例の生成

```sh
make knot-deformation
make knot-energy-flow
```

既定の出力先は `output/analysis/deformation-local` と `output/analysis/energy-flow-local`。同じ名前のディレクトリがすでにある場合は、既存結果を上書きせずに停止する。再計算するときは別の出力先を指定する。

```sh
make knot-energy-flow \
  ENERGY_FLOW_OUTPUT=output/analysis/energy-flow-n48 \
  ENERGY_FLOW_POINTS=48 \
  ENERGY_FLOW_FRAMES=31 \
  ENERGY_FLOW_STEPS=5 \
  ENERGY_FLOW_MODEL=fukuhara \
  ENERGY_FLOW_EXPONENT=2
```

既定は Scholtes の離散 Möbius エネルギーと指数 2 である。上の例は比較用の Fukuhara 型へ切り替えている。Make のターゲットを引数なしで実行すると、三葉 34 頂点と 8 の字 44 頂点には格子初期値を使い、五葉、七葉と $T(3, 4)$ には組み込み媒介曲線を使う。`ENERGY_FLOW_POINTS` は媒介曲線の頂点数だけを変え、格子初期値の頂点数は変えない。

`ENERGY_FLOW_FRAMES` は保存フレーム数の上限、`ENERGY_FLOW_STEPS` は保存間隔あたりの更新試行数である。射影勾配閾値、探索失敗、温度下限などの停止条件に先に達した場合は、その終端フレームを保存して終了する。最大反復数は両者から `(FRAMES - 1) × STEPS` と決まり、収束判定の代わりではなく暴走防止の上限として働く。

## 複数初期値の比較

同じ閉多角形へ可逆線形変形を施した複数の初期値から、Scholtes エネルギー降下を実行する。

```sh
make multistart
```

既定では三葉、8 の字、五葉結び目を各 3 初期値、32 頂点、9 フレーム、フレーム間 2 更新試行で比較する。出力先は `output/analysis/multistart-local` で、`report.md` と `multistart-comparison.svg` を直接開ける。既存結果を上書きしないため、条件を変える場合は新しい出力先を指定する。

```sh
make multistart \
  MULTISTART_OUTPUT=output/analysis/multistart-n48 \
  MULTISTART_POINTS=48 \
  MULTISTART_STARTS=5 \
  MULTISTART_FRAMES=21 \
  MULTISTART_STEPS=5
```

各初期値は、同じ弧長標本へ正の行列式をもつ線形写像を連続的に適用して作る。その後の等辺化と降下では、非隣接辺間距離に基づく型保存条件を各更新で検査する。得られるのは有限反復の数値比較であり、局所最小値への収束や収束先の個数を示すものではない。

## 頂点数・最適化法・PH 標本数の比較

```sh
make numerical-study
```

既定では三葉結び目について、24、32、48 頂点と、最急降下法、非線形共役勾配法、焼きなまし法の各組合せを比較する。`study.csv` には停止理由、試行数、受理率、エネルギー・勾配評価数、レトラクションの Newton 反復数、型保存検査数、経過時間、エネルギー、離隔距離、PH 指標、基準終端からの形状距離を保存する。比較中の PH は 48 個の等弧長点へそろえる。

`--optimizer fixed-step` を追加指定すれば、固定刻みも比較できる。これは過去の C 実装と考え方を比較する基準だが、現在の C++ では局所レトラクションと型保存監視を課すため、過去の実験そのものの再実行ではない。

単独の実験でも `--optimizer` で同じ 4 手法を選べる。`--relative-gradient-tolerance` で初期勾配に対する相対停止条件を加えられる。焼きなまし法では seed と温度スケジュールのほか、`--initial-temperature-scale` で予備提案のエネルギー差から初期温度を決められる。どちらも既定で無効なので、既存の実験条件は変わらない。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/annealing-trefoil \
  --curve trefoil \
  --optimizer simulated-annealing \
  --random-seed 1729 \
  --initial-temperature 1 \
  --cooling-rate 0.995 \
  --minimum-temperature 1e-8 \
  --annealing-displacement-fraction 0.02
```

## GitHub 向けレポート

同梱データから、比較 SVG、GIF、H.264 MP4、数値表を再生成する。

```sh
make repository-report
```

図と動画の出力先は `docs/assets/`。同じデータから日英の README の要約と、[英語](../numerical-results.md)・[日本語](numerical-results.md)の数値レポートを生成する。文面は `docs/report.toml` と `docs/ja/report.toml` に分けている。`make check-report` で再生成した文書と SVG がリポジトリの内容に一致するか確認できる。GIF は Markdown 内で直接動き、画像を選ぶと MP4 を開く。対話操作が不要なら、Web ダッシュボードを起動せず GitHub 上だけで結果を確認できる。

## 任意の閉多角形

各行に `x y z` を並べたファイルを用意し、`--input` で名前を付けて渡す。

```sh
sh scripts/analysis-env.sh .venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/custom-energy-flow \
  --input sample=data/my-polygon.txt \
  --frames 21 \
  --steps-per-frame 5 \
  --gradient-tolerance 1e-8 \
  --ph-points 64 \
  --exponent 2
```

互いに素な $p,q$ に対するトーラス結び目 $T(p,q)$ は `--torus LABEL=P,Q` で追加できる。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/torus-comparison \
  --torus torus-3-5=3,5 \
  --torus torus-4-5=4,5 \
  --energy scholtes --exponent 2
```

トーラス結び目でない例を増やすなら、組み込み grid diagram を指定する。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/grid-comparison \
  --grid 5_2 --grid 6_1 --grid 6_2 --grid 6_3
```

同じ格子結び目を異なる頂点数で比較する場合は、各辺の細分係数を `@` の後ろへ書く。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/trefoil-resolution \
  --lattice trefoil-n34=trefoil \
  --lattice trefoil-n68=trefoil@2 \
  --lattice trefoil-n102=trefoil@3
```

`--input`、`--lattice`、`--grid`、`--curve`、`--torus` は同じ実験内で併用できる。何も指定しなければ、2 種類の格子初期値と 3 種類の組み込み媒介曲線を使う。`--points` は組み込み媒介曲線と `--torus` の頂点数だけを制御し、格子初期値、grid diagram、外部入力の頂点数は各入力から決まる。

自明結び目を基準に含める場合は `--curve unknot` を明示する。円は組み込み入力だが、既定の 5 入力には含めない。

C++ だけを直接確認する場合は次を使う。

```sh
.build/numerics/knot-energy-flow points data/my-polygon.txt 21 5 scholtes 2 > trajectory.csv
```

格子初期値を直接使う場合は次のとおり。

```sh
.build/numerics/knot-energy-flow lattice trefoil 21 5 fukuhara 3 > trajectory.csv
```

Grid diagram を直接使う場合は次のとおり。

```sh
.build/numerics/knot-energy-flow grid 6_2 21 5 fukuhara 3 > trajectory.csv
```

細分係数を C++ へ直接渡す場合は専用モードを使う。

```sh
.build/numerics/knot-energy-flow \
  lattice-subdivided trefoil 2 21 5 fukuhara 3 > trajectory.csv
```

このコマンドが出力するのは変形の CSV だけで、PH や `results.json` は生成しない。入力ファイルの書式や前処理は [初期形状の入力](input-data.md) に記載している。

## ダッシュボード

```sh
make dashboard
```

既定では `examples/` のデータが開く。ブラウザから `http://127.0.0.1:8501` へアクセスする。待受先はループバックアドレスだけなので、外部には公開されない。

再計算したデータを最初から開くには、出力先を次のように指定する。データ保存先を変更する場合は、指定を変えて再起動する。ブラウザーから任意のファイルパスは送信しない。

```sh
make dashboard \
  DEFORMATION_DATA=output/analysis/deformation-local \
  ENERGY_FLOW_DATA=output/analysis/custom-energy-flow
```

描画処理だけを確かめる場合は、必要なデータを用意して `make check-dashboard` を実行する。

## 開発用コマンド

```sh
make hooks-setup
make format
make format-check
make check-security
```

Python は Ruff、C++ は clang-format、シェルは shfmt で整形する。`make check-security` は、ロック済み Python 環境の既知脆弱性、Python の静的所見、C++ 数値検査の ASan/UBSan 実行をまとめて確認する。モジュールの行数は複雑性を調べる弱い signal とし、分割の合否条件にはしない。分割は、数値幾何、目的関数、制約、探索、外部 I/O、可視化、実行制御等の変更理由、dependency、lifecycle、test boundary が異なる場合に行う。関連する algorithm と不変条件は、制御 flow を追える範囲へ局所化する。

2026-12-27 の監査で、[Pillow 13.0.0 の脆弱性](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)を検出した。ImageMath で整数の除算や剰余を計算すると、異常終了することがある。この時点で PyPI に修正版はなかった。[解析のテスト](../../scripts/check-analysis.py)では、三葉結び目の計算結果から 3 フレームの GIF を生成し、その過程で ImageMath の二項演算を呼ぶと失敗する。修正版が公開されたら、`pyproject.toml` の `analysis` グループと `uv.lock` を更新し、`make check-analysis` と `make check-security` を再実行する。

[監査スクリプト](../../scripts/check_dependency_audit.py)は、Pillow 13.0.0 の `CVE-2026-137940` だけを警告扱いにする。期限は日本時間の 2027 年 1 月 31 日までとする。期限内でも `pip-audit` が修正版を報告した場合は、その指摘で監査が失敗する。ほかの脆弱性を検出した場合や監査を完了できなかった場合も失敗する。

## データの再実行と復旧

保存結果の更新、部分失敗からの再実行、完了判定は [データ処理の実践手順](data-engineering-practice.md) を参照する。
