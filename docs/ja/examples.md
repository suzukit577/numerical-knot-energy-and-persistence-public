# 同梱データ

[English](../../examples/README.md) · [日本語の文書一覧](index.md)

同梱した数値例は初回公開に先立つ計算記録である。記録中の生成時のコミット ID は公開リポジトリから参照できない。公開にあたって差し替えた 4 種類の grid diagram は同梱例の入力には使っていない。再計算には[公開版の手順](getting-started.md)を使う。

GitHub 上の静的レポートとローカル画面をすぐ確認できるよう、主に標準的な媒介表示から作った小規模なデータを収録している。乱数を使わない同梱例は、同じ platform、lock file、C++ ビルド条件での再生成を想定する。異なる数学ライブラリの最下位ビットまでの一致は保証しない。

## 条件

- `deformation/`: 三葉・8 の字、32 頂点、9 フレームの可逆変形
- `scholtes-flow/`: 三葉・8 の字・五葉、32 頂点、9 フレームの Scholtes 離散 Möbius エネルギー
- `fukuhara-flow/`: 三葉・8 の字・五葉、32 頂点、9 フレームの Fukuhara 型、指数 `a = 3`
- `multistart/`: 三葉・8 の字・五葉、各 3 初期値、32 頂点、9 フレームの Scholtes 離散 Möbius エネルギー
- `lattice-flow/`: 三葉 34 頂点の格子初期値から、指数 `a = 3` の Fukuhara 型エネルギーを勾配閾値まで下げた README 動画用の例
- エネルギー変形: 通常の比較例は保存フレーム間に 2 更新試行、`lattice-flow/` は 5 更新試行、全長 1
- PH: HomCloud の非加重 Alpha filtration を使い、係数体は $\mathbb{F}_2$ で、パラメータは半径、次数は 1

省略していない完全な出力は、次のコマンドで生成できる。

```sh
make python-setup numerics

make knot-deformation \
  DEFORMATION_OUTPUT=output/analysis/example-deformation \
  DEFORMATION_POINTS=32 DEFORMATION_FRAMES=9

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-scholtes \
  --curve trefoil --curve figure-eight --curve cinquefoil \
  --points 32 --frames 9 --steps-per-frame 2 \
  --energy scholtes --exponent 2

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-fukuhara \
  --curve trefoil --curve figure-eight --curve cinquefoil \
  --points 32 --frames 9 --steps-per-frame 2 \
  --energy fukuhara --exponent 3 --gradient-tolerance 1e-8

make multistart \
  MULTISTART_OUTPUT=output/analysis/example-multistart \
  MULTISTART_POINTS=32 MULTISTART_STARTS=3 \
  MULTISTART_FRAMES=9 MULTISTART_STEPS=2

.venv/bin/python analysis/run_knot_energy_flow.py \
  output/analysis/example-lattice-flow \
  --lattice trefoil \
  --frames 201 --steps-per-frame 5 \
  --energy fukuhara --exponent 3 \
  --gradient-tolerance 0.1

make repository-report
```

## 収録ファイル

リポジトリに含めているのは、各実験の `results.json` と、結び目ごとの `trajectory.csv`、`summary.csv`、`pairs.csv`。multi-start 比較には、初期点列、各試行の同じ 3 種類の CSV、終端集計も含めている。HomCloud のバイナリ図とフレーム別メタデータは、容量と生成環境固有のパスを持ち込まないため省いており、再実行すれば生成される。

16 件のエネルギー変形では、目的関数がいずれも減少し、補間中の離隔距離の下界もすべて正だった。数値表は [数値計算の比較](numerical-results.md) に集約している。あくまで同梱条件での動作例であり、一般の結び目、離散化、エネルギー間の優劣について結論づけるものではない。
