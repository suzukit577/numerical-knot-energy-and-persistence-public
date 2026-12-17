# パーシステンス指標

[English](../persistence-metrics.md) · [日本語の文書一覧](index.md)

この文書は、`summary.csv` に保存する PH 指標の定義、単位、出典、実装上の境界規約をまとめる。PH の入力とファイル形式は [出力データ](data-analysis.md)、計算例は [数値計算の比較](numerical-results.md) を参照。

## 対象と記号

各フレームの頂点点群に対し、HomCloud の非加重 Alpha filtration を半径パラメータで計算する。ここで扱う図は、有限で対角線から数値精度を超えて離れた 1 次生成消滅対だけからなる。

```math
D=\{(b_i,d_i)\}_{i=1}^n,
\qquad
\ell_i=d_i-b_i\ge 0
```

$b_i$, $d_i$, 寿命 $\ell_i$ の単位は、正規化後の多角形と同じ長さの単位である。

理論上の零寿命対はパーシステンス図の対角線へ吸収される。格子点群のように filtration 値の一致が多い場合を考慮し、`compute_pd.py` は

```math
|d_i-b_i|
\le 64\,\varepsilon_{\mathrm{mach}}
\max(1,|b_i|,|d_i|)
```

を満たす対を保存対象から除く。これは入力点群の摂動ではなく、倍精度で対角線対を判定するための実装規約である。

## 寿命の要約

次の 3 列は、寿命ベクトルを直接要約した実装上の記述量である。

| 列 | 定義 | 読み方 |
| --- | --- | --- |
| `max_persistence` | $\max_i\ell_i$ | 最も長く残る有限クラス |
| `total_persistence` | $\sum_i\ell_i$ | 有限クラスの寿命の総和 |
| `l2_persistence` | $(\sum_i\ell_i^2)^{1/2}$ | 長寿命のクラスを相対的に強く反映するノルム |

空図ではすべて `0` とする。これらは一般に結び目不変量ではなく、頂点数、標本位置、全長の正規化に依存する。

## パーシステンスエントロピー

Chintakunta らは、バーの長さを総和で正規化した確率ベクトルに Shannon エントロピーを適用し、パーシステンスエントロピー（Persistence Entropy）を定義した [1]。正の寿命の総和を $L$ とすると、本実装も同じ定義を使う。

```math
L=\sum_i\ell_i,
\qquad
p_i=\frac{\ell_i}{L},
\qquad
H(D)=-\sum_i p_i\log p_i.
```

自然対数を使う。対数の底を変えると $H$ は定数倍されるが、正の寿命をもつ対の個数を $n_+$ として

```math
H_{\mathrm{norm}}(D)=\frac{H(D)}{\log n_+}
```

と正規化する。このとき $n_+\ge 2$ なら $0\le H_{\mathrm{norm}}\le 1$ となり、対数の底に依存しない。Atienza らはパーシステンスエントロピーの安定性と要約関数を詳しく扱っている [2]。

Chintakunta らの定義では、無限に続くバーへ有限長を割り当てる規約も置く。本実装はその規約を採用せず、`compute_pd.py` が分けて保存した本質的クラスを Entropy の入力から除外し、有限対だけを使う。この違いがあるため、有限対と本質的対の扱いをそろえずに他の計算結果と比較しない。

空図、総寿命が `0` の図、正の寿命をもつ対が 1 個だけの図では、分母が定義できないため `normalized_persistence_entropy = 0` とする。これは本実装の境界規約である。零寿命の対は $0\log 0$ を避けるためエントロピー和から除く。

値が大きいほど、寿命の比率が一様に近い。穴の数が多い、結び目が複雑である、エネルギーが大きい、といったことを単独で意味しない。

## Bottleneck 距離

対角線を無限重複度で加えた二つの図 $D,E$ に対し、Bottleneck 距離を

```math
d_B(D,E)
=\inf_{\gamma:D\to E}
\sup_{x\in D}\lVert x-\gamma(x)\rVert_\infty
```

とする。ここで $\gamma$ は対角線への対応も許す全単射である。この距離と安定性の基礎は Cohen-Steiner、Edelsbrunner、Harer [3] を参照。

`bottleneck_from_initial` はフレーム 0 の図からの距離で、`persim.bottleneck` を使う [5]。点 $(b, d)$ を対角線へ送るコストは $(d-b)/2$ である。したがって、一方が空図の場合は、他方の最大寿命の半分になる。

## Wasserstein 対応コスト

パーシステンス図上の Wasserstein 距離の一般的な枠組みは Mileyko、Mukherjee、Harer [4] を参照。本実装の `wasserstein_from_initial` は `persim.wasserstein` の規約に合わせ、ユークリッド距離を基礎コストとする 1-Wasserstein 型の総対応コストを保存する [5]。

```math
W_{1,2}(D,E)
=\inf_{\gamma:D\to E}
\sum_{x\in D}\lVert x-\gamma(x)\rVert_2.
```

`persim` は Hungarian 法で最小対応を求める。点 $(b,d)$ を対角線へ送るコストは $(d-b)/\sqrt{2}$ なので、一方が空図の場合は、他方の全寿命の和を $\sqrt{2}$ で割った値になる。

文献によっては、基礎ノルムに $L^\infty$ を使う、コストを $p$ 乗して最後に $1/p$ 乗するなど、別の規約を「Wasserstein 距離」と呼ぶ。比較時には列名だけで判断せず、上の規約をそろえる必要がある。

## 実装箇所と検査

- `analysis/persistence_metrics.py`: 寿命要約、パーシステンスエントロピー、図間距離。
- `analysis/compute_pd.py`: HomCloud による有限 1 次生成消滅対の生成。
- `scripts/check-analysis.py`: 空図、既知の小図、同一図の距離を含む回帰検査。

保存値は記述統計であり、統計的有意性を自動的に与えない。複数条件を比較するときは、頂点数、全長、filtration、係数体、有限対の扱いを固定する。

## 参考文献

1. Harish Chintakunta, Thanos Gentimis, Rocío González-Díaz, María-José Jiménez, and Hamid Krim, “An Entropy-Based Persistence Barcode,” *Pattern Recognition* 48 (2015), 391–401. [DOI](https://doi.org/10.1016/j.patcog.2014.06.023), [公開原稿](https://idus.us.es/items/00ded3ee-a5b6-49cf-9240-678ab8e355f3).
2. Nieves Atienza, Rocío González-Díaz, and Manuel Soriano-Trigueros, “On the Stability of Persistent Entropy and New Summary Functions for Topological Data Analysis,” *Pattern Recognition* 107 (2020), 107509. [DOI](https://doi.org/10.1016/j.patcog.2020.107509).
3. David Cohen-Steiner, Herbert Edelsbrunner, and John Harer, “Stability of Persistence Diagrams,” *Discrete & Computational Geometry* 37 (2007), 103–120. [DOI](https://doi.org/10.1007/s00454-006-1276-5).
4. Yuriy Mileyko, Sayan Mukherjee, and John Harer, “Probability Measures on the Space of Persistence Diagrams,” *Inverse Problems* 27 (2011), 124007. [DOI](https://doi.org/10.1088/0266-5611/27/12/124007).
5. scikit-tda, `persim` documentation: [`bottleneck`](https://persim.scikit-tda.org/en/latest/reference/stubs/persim.bottleneck.html) and [`wasserstein`](https://persim.scikit-tda.org/en/latest/reference/stubs/persim.wasserstein.html).
