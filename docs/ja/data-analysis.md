# 出力データ

[English](../data-analysis.md) · [日本語の文書一覧](index.md)

変形計算と PH 解析が何を保存し、各列をどう読めばよいかをまとめる。計算手順は [セットアップと実行](getting-started.md)、入力点列は [初期形状の入力](input-data.md)、エネルギーの定義は [Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md) と [Fukuhara 型](fukuhara-type-energy.md) を参照。

## PH を計算する対象

可逆変形の同梱例には、三葉結び目と8 の字結び目の標準的な媒介表示を使っている。エネルギー変形は、組み込み格子結び目、grid diagram、組み込み媒介曲線、一般のトーラス結び目、任意の頂点列を受け取る。C++ 側では、入力の全長を 1 にそろえ、等辺閉多角形へ移してから降下を始める。

PH を計算するのは、折れ線全体ではなく各フレームの点群である。既定では多角形の頂点を使う。`--ph-points M` を指定した場合は、C++ が折れ線上に $M$ 個の等弧長点を取り、最適化の頂点数とは独立な点群を HomCloud へ渡す。HomCloud の非加重 Alpha filtration を係数体 $\mathbb{F}_2$ と半径パラメータで計算し、有限な 1 次生成消滅対を保存する。接続順序は再標本化までにだけ使い、PH には渡さない。

点群が入力空間を張らない場合、たとえば $\mathbb{R}^3$ 内の平面円の場合は、PH 計算に限ってアフィン包の正規直交座標へ移す。この変換は点間距離を保つので Alpha filtration とパーシステンス図を変えない。元の座標列はそのまま `frame-*.txt` に保存し、`metadata.json` の `ambient_dimension`、`intrinsic_dimension`、`affine_projection` に計算時の座標次元と変換の有無を記録する。入力へ摂動を加えたり、折れ線の座標を置換したりはしない。

格子点群では複数の単体が同じ filtration 値をもつため、理論上は対角線上にある零寿命対が浮動小数点演算では数 ulp だけずれることがある。本実装は、64 倍の機械イプシロン以内の寿命をもつ対を対角線対として除外し、除外数を各フレームの `metadata.json` に記録する。それより大きな負の寿命は計算エラーとして扱い、入力点群へ摂動は加えない。

## 出力構成

出力先の構成は次のとおり。`<label>` には `trefoil` のような組み込み名か、`--input LABEL=PATH` で指定した `LABEL` が入る。

```text
results.json
<label>/
  input-points.txt       # 外部入力のときだけ存在
  trajectory.csv
  summary.csv
  pairs.csv
  frames/
    frame-000.txt
    frame-000-h1/
      alpha.pdgm
      pairs.csv
      diagram.png
      metadata.json
```

- `results.json`: 実験共通のパラメータ、PH の設定、入力元、入力ごとの要約
- `input-points.txt`: C++ が読んだ外部入力のコピー
- `trajectory.csv`: 各フレーム・各頂点の座標と C++ 診断量
- `summary.csv`: フレーム単位の幾何量、エネルギー、PH 要約量
- `pairs.csv`: フレーム番号を付けた有限 1 次生成消滅対
- `frames/`: PH へ渡した点群、HomCloud の図、バイナリ図、メタデータ

`results.json` のトップレベルには最適化法とその設定を置く。焼きなまし法以外では、乱数と温度の項目は `null` になる。`initial_temperature_scale` が正の場合は、16 個の予備提案で得た $|\Delta E|$ の中央値にこの係数を掛け、解決後の値を各入力の `resolved_initial_temperature` に保存する。`frame_count_limit` は指定した保存フレーム数の上限、`frame_count` は全入力で一致する場合の実保存数である。入力ごとに停止時刻が異なる場合、トップレベルの `frame_count` は `null` になり、各 `knots` 要素の `saved_frame_count` を参照する。`knots` には、各入力の試行数、受理数、棄却理由、評価回数、経過時間も記録する。

`provenance` には Git commit、追跡ファイルの dirty 状態、OS、Python、C++ コンパイラ、標準ライブラリ、Eigen、ビルドフラグを保存する。同じ seed の乱数ビット列は標準ライブラリの分布実装に依存しないが、`sin`、`cos`、`log` などの最下位ビットまで異なる platform 間でバイト単位の一致は保証しない。

各フレームの `metadata.json` には、PH へ渡す前の点群の SHA-256、入力空間と内在次元、対角線対の除外数、Python、NumPy、HomCloud のバージョンを記録する。`examples/` に置いているのは、表示に必要な `results.json` と 3 種類の CSV だけ。フレームごとの点群、PH 図、メタデータは再実行時に生成される。

## Multi-start 比較の出力

`make multistart` は複数のエネルギー変形を一つの実験としてまとめ、通常のフレーム出力に加えて次を保存する。

```text
results.json
starts.csv
starts/<knot>/deformation.csv
starts/<knot>/start-XX.txt
energy-flow/<label>/...
runs.csv
knot-summary.csv
multistart-comparison.svg
report.md
```

- `starts.csv`: 初期値ラベル、結び目名、変形パラメータ、点列ファイル
- `runs.csv`: 各試行の初期・終端エネルギー、減少率、離隔距離、終端 PH 要約
- `knot-summary.csv`: 同じ結び目に属する初期・終端エネルギーの幅と、終端 PH 図間距離の最大値
- `report.md`: 条件、比較図、結び目ごとの要約、解釈上の制約

`terminal_bottleneck_diameter` と `terminal_wasserstein_diameter` は、同じ結び目の全初期値対について終端 PH 図の距離を計算し、その最大値を取る。`maximum_final_gradient_norm` と `minimum_transition_bound` は、終端値を収束先と誤認しないための診断量である。ここでいう diameter は有限集合の数値的な直径であり、極限集合や最小元集合の直径ではない。

## フレームの意味

外部ファイルをそのままフレーム 0 として使うわけではない。全長を 1 にそろえ、自己交差を監視しながら等辺化した結果がフレーム 0 になる。したがって、`input-points.txt` は前処理前、`frames/frame-000.txt` は前処理後の頂点列を表す。

保存するフレームとフレームの間には、複数の更新試行が入る。焼きなまし法では棄却された試行も `iteration` に数えるが、`accepted_step` には数えない。`transition_clearance_lower_bound` には、その間に受理された各更新で得た下界のうち最小のものを記録する。受理がなければ現在配置の離隔距離を記録する。保存フレームだけを直接結んで計算した値ではない。

射影勾配閾値、探索失敗、温度下限などへ達した場合は、その状態を終端フレームとして保存して終了する。指定したフレーム数まで同じ終端形状を複製しないため、実保存数は入力ごとに異なり得る。

`time` は各試行の保存フレームを $0$ から $1$ へ線形に割り当てた表示用の値で、物理時間でも更新回数でもない。早期停止時刻が異なる試行では、同じ `time` が同じ反復数を表さない。このため、複数試行を重ねる比較図とエネルギー変形のローカル画面では `accepted_step` を横軸に使う。可逆写像だけを表示する変形例では、従来どおり変形パラメータとして `time` を使う。

## 保存する指標

| 列 | 意味 |
| --- | --- |
| `energy` | `results.json` の `energy_model` で選んだ目的関数 |
| `gradient_norm` | 閉等辺多角形の接空間へ射影した勾配のノルム |
| `iteration` | 停止判定を含む更新試行数 |
| `accepted_step` | 実際に受理された更新数 |
| `termination_code` | 0: 継続中、1: 勾配閾値、2: 最大反復、3: 探索失敗、4: 勾配計算失敗、5: 温度下限、6: 方向生成失敗 |
| `converged` | `termination_code` が 1 の場合だけ 1 |
| `temperature` | 焼きなまし法で最後に提案へ使った温度。他の手法では 0 |
| `polygon_length` | 折れ線の全長。エネルギー変形では1 |
| `max_edge_error` | 目標辺長 `1/N` からの最大絶対誤差 |
| `min_nonadjacent_edge_distance` | 頂点を共有しない辺同士の最小距離 |
| `min_clearance_edge_i`, `min_clearance_edge_j` | 最小離隔を与える巡回辺番号 |
| `min_clearance_index_separation` | その辺対の巡回添字差 |
| `nonlocal_clearance` | 添字差 3 以上の辺対に限定した診断用最小距離 |
| `transition_clearance_lower_bound` | 受理ステップの直線補間中に残る離隔距離の数値的下界 |
| `rejected_by_retraction`, `rejected_by_guard`, `rejected_by_energy` | 制約回復、型保存、エネルギー条件ごとの累積棄却数 |
| `energy_evaluations`, `gradient_evaluations` | 最適化内の累積評価数。保存時の診断再評価は含まない |
| `retraction_attempts`, `retraction_newton_iterations`, `guard_checks` | 制約回復と型保存検査の累積仕事量 |
| `elapsed_seconds` | 初期化後からそのフレームまでの壁時間 |
| `birth_radius`, `death_radius` | 有限 1 次クラスの生成・消滅半径 |
| `max_persistence` | 一つのフレームで最大の寿命 |
| `total_persistence` | 有限対の寿命の総和 |
| `l2_persistence` | 寿命ベクトルの $L^2$ ノルム |
| `persistence_entropy` | 寿命の比率から求めたパーシステンスエントロピー |
| `normalized_persistence_entropy` | $H/\log n$ による正規化値 |
| `bottleneck_from_initial` | フレーム 0 の図からの Bottleneck 距離 |
| `wasserstein_from_initial` | フレーム 0 の図からの `persim` の 1-Wasserstein 型対応コスト |

数式、単位、空図の扱い、`persim` が採用する基礎ノルム、各指標の出典は [PH 指標](persistence-metrics.md) にまとめている。特に `wasserstein_from_initial` は、文献で使われるすべての Wasserstein 規約と同じとは限らない。

`pairs_over_0_005` は、変化を眺めやすくするために固定閾値で数えた件数である。統計的有意性や位相的な判定を意味しない。パーシステンスエントロピーと図間距離も同様に記述量であり、それだけで結び目型を識別しない。

## 図の読み方

[数値計算の比較](numerical-results.md) では、目的関数を初期値で割った値と Bottleneck 距離を、初期形状ごとに並べる。動画は同じ時刻の 3 次元折れ線とパーシステンス図を横に置く。

ローカル画面ではフレームを選び、同じ組を対話的に確認できる。軸の範囲と点の色尺度はデータセット全体で固定し、下段では自己交差までの余裕、エネルギー、PH 要約量を同じ時間軸で追う。

点群 PH を見ると、頂点配置がもつ多尺度の構造が変形とともにどう動くかを観察できる。ただし、点群 PH だけから結び目型を分類したり、連続な結び目の位相不変量を求めたりはできない。結び目型が保たれるという説明は、可逆写像または更新時の非交差検査に基づくもので、PH から導いているわけではない。

## 頂点数・最適化法の比較出力

`make numerical-study` は条件ごとの通常出力に加えて `study.csv` を作る。試行数だけでなく、エネルギー・勾配評価数、Newton 反復数、型保存検査数、壁時間を保存する。これにより、同じ反復上限だけではなく、計算予算の差も併記できる。`shape_rms_to_reference` は、両終端多角形を全長 1 に正規化し、同じ個数へ等弧長再標本化した後、平行移動、[Kabsch 法](https://doi.org/10.1107/S0567739478001680)による向きを保つ回転、巡回始点、曲線の向きを最適化した RMS 距離である。鏡映は許さない。
