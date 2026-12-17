# 初期形状の入力

[English](../input-data.md) · [日本語の文書一覧](index.md)

エネルギー変形の初期値には、組み込み格子結び目、grid diagram、組み込み媒介曲線、一般のトーラス結び目、または頂点を巡回順に並べたファイルを使う。実行コマンドは [セットアップと実行](getting-started.md)、計算後のファイルは [出力データ](data-analysis.md) を参照。

## 組み込み格子結び目

修士論文の数値実験で用いた次の 2 初期値を収録している。

| 名前 | 頂点数 | 初期形状 |
| --- | ---: | --- |
| `trefoil` | 34 | 単純立方格子上の三葉結び目 |
| `figure-eight` | 44 | 単純立方格子上の 8 の字結び目 |

各頂点は $\mathbb{Z}^3$ にあり、巡回的に隣り合う頂点の差は座標軸方向の単位ベクトルである。この条件は C++ のコンパイル時検査と数値検査で確認する。格子頂点列は初期値そのものなので、再現に必要な最小データとしてソースコードに収録する。反復途中の大量の頂点列は収録しない。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/lattice-energy-flow \
  --lattice trefoil \
  --lattice figure-eight
```

`--lattice thesis-trefoil=trefoil` のように `LABEL=NAME` と書けば、同じ形状へ別の出力名を付けられる。

### 同じ折れ線の辺細分

名前の後ろへ `@FACTOR` を付けると、各辺を同じ本数へ分割する。例えば三葉結び目の 34 辺を 2 分割、3 分割すると、それぞれ 68 頂点、102 頂点になる。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/trefoil-resolution \
  --lattice trefoil-n34=trefoil \
  --lattice trefoil-n68=trefoil@2 \
  --lattice trefoil-n102=trefoil@3
```

細分点は元の各線分上に等間隔で置くため、折れ線の像と結び目型は変わらない。変わるのは頂点点群と離散エネルギーである。したがって、これは形状差ではなく離散化密度の影響を調べる入力になる。係数は 1 以上 32 以下、細分後の頂点数は 2000 以下に制限する。入力元の `subdivision` は `results.json` に保存する。

## Grid diagram から作る格子結び目

Grid diagram は $N\times N$ 格子上の $2N$ 点で結び目を表す。各行と各列にはちょうど 2 点があり、同じ行の点を水平に、同じ列の点を垂直に結ぶ。交差では垂直線を上にする。

実装では水平線を $z=0$, 垂直線を $z=1$ に置き、印のある格子点で高さ方向の辺を加える。長い線分は単位辺へ分割する。このため、結果は `LatticeKnot` と同じ単純立方格子上の等辺閉多角形になる。構成時には、行列条件、全頂点の次数が 2 であること、グラフが単一閉路であることを検査する。

現在の組み込みデータは次の 4 種類。頂点数は 3 次元格子へ展開した後の値である。

| 名前 | Grid size | 頂点数 |
| --- | ---: | ---: |
| `5_2` | 7 | 54 |
| `6_1` | 8 | 64 |
| `6_2` | 8 | 72 |
| `6_3` | 8 | 74 |

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/grid-family \
  --grid 5_2 \
  --grid 6_1 \
  --grid 6_2 \
  --grid 6_3
```

`--grid six-two=6_2` のような別名も使える。出典 URL は各実験の `results.json` にも保存する。結び目型の名前は出典に基づくラベルであり、この実装が不変量を計算して再認証したものではない。

### 数値表現の出典

4 件とも C. Livingston と A. H. Moore の [KnotInfo](https://knotinfo.org/) に由来する。2026年12月17日に Sebastian Oehms の [database-knotinfo 2026.12.7](https://pypi.org/project/database-knotinfo/2026.12.7/) から次の手順で取得した。

1. 配布ページから `database_knotinfo-2026.12.7-py3-none-any.whl` をダウンロードする。認証は不要。SHA-256 は `802649cfb8cb3b95722ca687a5e9adb0689cbae432cdb3729af787fb5c63665d`。
2. wheel を ZIP として開き、`database_knotinfo/csv_data/knotinfo_data_complete.csv` を縦棒区切りで読む。`name` が上表の各名前と一致する行の `grid_notation` を選ぶ。
3. 1 始まりの座標対を順序も含めて保ち、[C++ の定義](../../numerics/knot_energy_flow/grid_diagram.cpp) に整数の組として記載する。wheel と CSV はリポジトリに含めない。通常の実行に再取得は不要。

配布版はライセンスを GPL と表示し、同梱のライセンス全文はこのリポジトリの [GPL 第 3 版](../../LICENSE) と一致する。ここで使うのはこの配布版の数値であり、KnotInfo の解説図や他の数表まで同じ条件で配布できるとは限らない。結び目型が同じでも、格子表示が異なれば初期座標や頂点数が変わる。結果を比較するときは `results.json` の出典と細分係数も確認する。

Grid diagram 由来の辺も `--grid six-two-dense=6_2@2` のように細分できる。構成した 3 次元格子閉路を先に確定し、その各辺を分割するため、交差の上下関係は変わらない。

## 媒介曲線とトーラス結び目

組み込み曲線は次の 6 種類。

| 名前 | 曲線 |
| --- | --- |
| `unknot` | 単位円（自明結び目の基準入力） |
| `trefoil` | トーラス結び目 $T(2,3)$ |
| `figure-eight` | 8 の字結び目の媒介表示 |
| `cinquefoil` | トーラス結び目 $T(2,5)$ |
| `septfoil` | トーラス結び目 $T(2,7)$ |
| `torus-3-4` | トーラス結び目 $T(3,4)$ |

このほか、互いに素な整数 $2\le p,q\le32$ を `--torus LABEL=P,Q` で指定できる。互いに素でない場合は複数成分のトーラス絡み目になるため、現在の入口では受け付けない。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/torus-family \
  --torus torus-3-5=3,5 \
  --torus torus-4-5=4,5
```

組み込み媒介曲線とトーラス指定はデモと回帰検査用の初期値であり、最適化アルゴリズムはこれらの名前に依存しない。三葉結び目と 8 の字結び目について格子初期値ではなく媒介曲線を使う場合は、明示的に `--curve trefoil --curve figure-eight` を指定する。

自明結び目を比較基準に加える場合は `--curve unknot` を指定する。既定実験の構成と実行時間を変えないため、`unknot` は省略時の入力一覧には加えていない。

任意の形状を使う場合は、巡回順に並べた頂点列を `--input LABEL=PATH` で指定する。`--input` は複数回書ける。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/custom-energy-flow \
  --input sample=data/my-polygon.txt \
  --frames 21 --steps-per-frame 5 --exponent 2
```

格子結び目、grid diagram、組み込み曲線、一般のトーラス結び目、外部ファイルを同じ実験で比較することもできる。

```sh
.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/mixed-energy-flow \
  --lattice trefoil-lattice=trefoil \
  --grid twist-knot=5_2 \
  --curve trefoil \
  --torus torus-3-5=3,5 \
  --input candidate=data/candidate.csv
```

`LABEL` は出力ディレクトリ名とダッシュボード上の表示名になる。英数字、ピリオド、アンダースコア、ハイフンだけを使い、同じ実験内で重複させない。

## 点列ファイル

1 行に 1 頂点を書き、`x y z` の 3 列を空白またはカンマで区切る。空行と `#` 以降は読み飛ばす。

```text
# 頂点は折れ線をたどる順序で並べる
1.0, 0.0, 0.0
0.8, 0.4, 0.1
0.3, 0.7, 0.2
```

頂点数は16以上2000以下。最後の頂点と最初の頂点は自動で結ぶため、先頭の点を末尾にもう一度書く必要はない。点は辺をたどる順序で並べる。コード側で順序を推定したり、最近傍順に並べ直したりはしない。

指定したファイルは、実験ディレクトリ内の `input-points.txt` へコピーされる。C++ が読むのもこのコピーなので、計算後に元ファイルを編集しても結果との対応は崩れない。入力点列を公開用データに含める場合は、再配布してよいデータかを別途確認する。

## 前処理

入力点列からフレーム 0 を作る手順は次のとおり。

1. 頂点を記載順に結び、末尾と先頭を結んで閉多角形とする。
2. 先頭頂点を原点へ移し、正の一様拡大縮小によって全長を1にする。
3. 各辺の正規化と辺平均の減算を交互に行い、辺長 `1/N` の閉等辺多角形へ移す。
4. 各交互射影の前後で非隣接辺間距離と最大頂点変位を比較し、補間中の正の離隔下界を確認する。
5. 条件を満たした等辺多角形をフレーム 0 とし、エネルギー降下と点群 PH を開始する。

平行移動と正の一様拡大縮小では結び目型は変わらない。一方、等辺化では形が変わるため、各小ステップで自己交差が起きないことを調べる。初期点列がすでに自己交差している場合や、等辺化の途中で正の離隔距離を保証できない場合は計算を中止する。

組み込み格子結び目と grid diagram 由来の多角形は、細分後も閉じた等辺多角形である。したがって、前処理による形状変更は平行移動と正の一様拡大縮小だけである。

## 保証しないこと

`LABEL` は実験を見分けるための名前にすぎず、結び目型を表す保証はない。コードは入力の結び目型を判定せず、点列の再標本化も行わない。点の密度が大きく偏っていると、等辺化による移動が大きくなり、安全条件を満たせず停止する場合がある。

PH の対象は各フレームの頂点集合であり、折れ線全体ではない。頂点数、標本位置、全長正規化はパーシステンス図の値に影響するため、異なる入力を比較するときはこれらの条件をそろえる必要がある。
