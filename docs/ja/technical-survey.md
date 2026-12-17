# 技術サーベイ：結び目エネルギー、最適化、点群 PH

[English](../technical-survey.md) · [日本語の文書一覧](index.md)

この文書は、本プロジェクトと既存研究の関係を俯瞰する。数式の導出や実装規約は、[Scholtes の離散 Möbius エネルギー](scholtes-mobius-energy.md)、[Fukuhara 型エネルギー](fukuhara-type-energy.md)、[閉等辺多角形上の最適化](manifold-optimization.md)、[PH 指標](persistence-metrics.md) に分けた。

公開済みの文献とソフトウェア資料だけを参照する。修士課程の数値実験と当時の C 実装も著者本人によるが、このリポジトリは過去のコードを移植したものではない。公開された定式化をもとに、入力、目的関数、最適化、PH 指標を同じ条件で比較できる実験として再構成している。

## 1. 問題を四つに分ける

| 層 | 対象 | 役割 |
| --- | --- | --- |
| 幾何 | 順序付き頂点が作る閉多角形 | 変形させる対象 |
| エネルギー | 頂点間距離から作る汎関数 | 最適化の目的関数 |
| 位相 | 折れ線が自己交差しないこと | 更新経路の安全条件 |
| データ解析 | 各時刻の頂点点群 | PH で観察する対象 |

エネルギーは結び目型そのものではない。点群 PH も結び目型を判定しない。結び目型を保つ根拠は、更新の途中を含めて折れ線が埋め込みであり続けることにある。

## 2. 初期形状の grid diagram

Grid diagram は、各行・各列にちょうど 2 点を置き、水平線と垂直線で結び、交差では垂直線を上にする有限表示である [18]。本実装は水平成分と垂直成分を異なる高さへ置き、単純立方格子上の閉多角形へ変換する。格子表示には Legendrian Knot Atlas [19] の X–O permutation などがある。組み込みの $5_2, 6_1, 6_2, 6_3$ には、KnotInfo の [database-knotinfo 配布版](input-data.md#数値表現の出典) にある格子座標を使う。これは初期値データの出典であり、最適化後の結び目型を PH から同定する根拠ではない。

格子多角形の各辺を同じ比率で細分すれば、折れ線の像は変わらず、頂点点群だけが密になる。本実装はこの操作を独立した初期値パラメータとして扱う。離散エネルギーは頂点対の個数に、点群 PH は標本点に依存するため、異なる細分係数の値を連続極限の証明なしに同一視しない。

## 3. 結び目エネルギー

Fukuhara は多角形結び目のエネルギーを提示した [1]。O'Hara は、曲線上の 2 点間のユークリッド距離と内在距離を比較する正則化積分を導入した [2]。Freedman–He–Wang は、そのうち Möbius 不変なエネルギーを詳しく調べた [3]。

本プロジェクトの Fukuhara 型目的関数は、公開テクニカルレポート [4] に記載された逆べき頂点対和である。

```math
E_{N,a}(v)
=\frac{1}{a}\sum_{0\le i\lt j\lt N}\lVert v_i-v_j\rVert^{-a}.
```

レポートは辺長 1、本実装は全長 1 に固定する。エネルギーは拡大率 $\lambda$ に対して $\lambda^{-a}$ 倍になるので、尺度が異なる値を直接比較できない。頂点数を変えると頂点対の個数も変わる。

Scholtes の離散エネルギーと Fukuhara 型の実装は、いずれも頂点対の和である。辺の内部同士が接近しても直接の発散項は生じないため、自己交差の回避はエネルギーの性質ではなく、更新ごとの型保存ガードが担う。終端エネルギーだけで収束先を比較せず、最小離隔を与える辺対、非局所離隔、棄却理由、終端勾配を併記する。

既定の目的関数は、Scholtes [5, 式 (2)] の離散 Möbius エネルギーである。全長 1 の等辺多角形では $h=1/N$ として

```math
E_{\mathrm{disc}}(v)
=\sum_{i\ne j}h^2
\left(
\lVert v_i-v_j\rVert^{-2}
-d_p(v_i,v_j)^{-2}
\right)
```

と定める。Scholtes はこの離散エネルギーの $\Gamma$ 収束と、等辺 $N$ 角形全体での一意な最小元が正 $N$ 角形であることを示した。これらは目的関数の性質であり、現在の有限回の最適化が大域最小元へ収束することまでは保証しない。

## 4. 閉等辺多角形上の最適化

辺ベクトルを $e_i=v_{i+1}-v_i$, 共通辺長を $\ell$ とすると、平行移動を除いた配置空間は

```math
\mathcal{P}_{N,\ell}
=\left\{(e_i)\in(S^2_\ell)^N
\mathrel{\Big|}\sum_i e_i=0\right\}
```

となる。固定辺長多角形のモジュライ空間は Kapovich–Millson [6] が詳しく扱っている。現在のコードは回転で割らず、3 次元座標を保持する。非共線な正則部分の次元は $2N-3$ である。

周囲勾配を接空間へ直交射影し、接ベクトルから閉等辺多角形へ戻る局所レトラクションを使う。この基本構造は多様体上の最適化 [7, 8] に沿う。レトラクションは、各辺を共通長へ正規化した後の閉路残差が $0$ になる $3$ 次元の乗数を Newton 法で解く。非共線配置の近傍では陰関数定理を使って $R_e(0)=e$ と $\mathrm{D}R_e(0)=\mathrm{id}$ を確認できる。詳細は [閉等辺多角形上の最適化](manifold-optimization.md) に示した。

最急降下法は目的関数の厳密な減少まで刻み幅を半減するが、Armijo [9] の十分減少条件は課さない。比較用の固定刻みではエネルギー増加を許す。非線形共役勾配法は PR+ 方向、接空間射影によるベクトル輸送、Armijo 条件を使う。焼きなまし法は接空間上の確率的提案と Metropolis 採否 [21]、幾何冷却 [22] を使う。すべての手法に同じ等辺制約と型保存条件を課すが、有限実験から一般的な収束を主張しない。

## 5. 更新中の結び目型

離散時刻の両端が埋め込みでも、その間の補間で辺が交差する可能性がある。更新前の非隣接辺間距離を $c$, 対応頂点の最大変位を $d$ とする。頂点を直線補間すると、補間中の非隣接辺間距離は $c-2d$ 以上である。

本実装は、すべての受理ステップでこの下界が正かを調べる。これは倍精度計算による逐次的な安全検査であり、区間演算による形式認証ではない。入力の結び目型を同定する検査でもない。

## 6. 頂点点群の PH

有限点群 $P\subset\mathbb{R}^3$ に対する Alpha filtration は、半径を増やしたときの点群近傍の変化を有限単体複体で表す。パーシステントホモロジーのアルゴリズム上の基礎は Edelsbrunner–Letscher–Zomorodian [10] にさかのぼる。本プロジェクトでは HomCloud [11, 12] を使い、係数体 $\mathbb{F}_2$ と半径パラメータで有限な 1 次生成消滅対を計算する。

既定で PH へ渡すのは頂点集合

```math
P_t=\{v_0(t),\ldots,v_{N-1}(t)\}
```

であり、辺の接続順序ではない。点数を明示した場合は、折れ線上の等弧長点群を C++ で作り、最適化の頂点数とは独立に PH へ渡す。したがって、同じ結び目型でも空間内の形や標本点が違えば図は変わる。異なる結び目型が似た図をもつ可能性も排除できない。

パーシステンス図の安定性は Cohen-Steiner–Edelsbrunner–Harer [13]、幾何複体に対する安定性は Chazal–de Silva–Oudot [14] を参照。この安定性は、小さな入力摂動に対する図の変化を制御するものであり、点群 PH を結び目不変量にするものではない。

## 7. PH の要約と図間距離

パーシステンスエントロピーは Chintakunta ら [15] の定義に従い、バーの寿命 $\ell_i$ を総寿命で正規化して Shannon エントロピーを計算する。安定性と関連する要約関数は Atienza ら [16] が扱っている。

Bottleneck 距離は図の安定性理論で標準的に使われる [13]。Wasserstein 距離の測度論的な枠組みは Mileyko–Mukherjee–Harer [17] を参照。本実装は `persim` の具体的なコスト規約を使うため、基礎ノルムと空図の扱いを [PH 指標](persistence-metrics.md) に明記した。

最大寿命、寿命の総和、パーシステンスエントロピー、図間距離に加えて $L^2$ ノルムも記述量として使う。いずれもエネルギーに対する単調性や、結び目型を識別する能力は仮定しない。

## 8. 終端形状の比較

異なる頂点数の終端形状は、全長 1 へ正規化し、共通の点数へ等弧長再標本化して比較する。対応点を重心へ移し、Kabsch [20] の特異値分解で向きを保つ最適回転を求める。さらに巡回始点と曲線の向きについて最小を取るが、鏡映は許さない。得られる RMS 値は有限標本上の記述量であり、結び目型の距離ではない。

## 9. 何を検証し、何を残しているか

現在の検査対象は次のとおり。

- 2 種類の目的関数について、解析勾配と有限差分方向微分の一致。
- 接空間射影後の直交条件と閉路条件。
- レトラクション後の辺長誤差、閉路誤差、一階条件。
- 最急降下の目的関数減少、共役勾配の Armijo 受理、焼きなましの seed 再現性。
- 全最適化法で受理された更新の正の補間下界。
- C++ と Python で独立に求めた非隣接辺間距離の一致。
- 一般のトーラス結び目、grid diagram、外部頂点列の処理。
- HomCloud の半径規約と PH 指標の境界条件。

未解決なのは $N\to\infty$ の極限、最小元への収束、浮動小数点誤差を含む形式認証、入力の結び目型の自動同定、エネルギーと PH 指標の統計的な関係である。

## 参考文献

1. Shinji Fukuhara, “Energy of a Knot,” in *A Fête of Topology*, Academic Press, 1988, pp. 443–451. [書誌情報](https://ndlsearch.ndl.go.jp/books/R100000002-I000003176632).
2. Jun O'Hara, “Energy of a Knot,” *Topology* 30 (1991), 241–247. [DOI](https://doi.org/10.1016/0040-9383(91)90010-2).
3. Michael H. Freedman, Zheng-Xu He, and Zhenghan Wang, “Möbius Energy of Knots and Unknots,” *Annals of Mathematics* 139 (1994), 1–50. [論文](https://annals.math.princeton.edu/1994/139-1/p01).
4. Takumi Suzuki, “結び目のパーシステントホモロジー,” 第 20 回数学総合若手研究集会, 2024. [公開 PDF](https://www.math.sci.hokudai.ac.jp/~wakate/mcyr/2024/pdf/suzuki_takumi.pdf).
5. Sebastian Scholtes, “Discrete Möbius Energy,” *Journal of Knot Theory and Its Ramifications* 23 (2014), 1450045. [DOI](https://doi.org/10.1142/S021821651450045X), [arXiv](https://arxiv.org/abs/1311.3056).
6. Michael Kapovich and John J. Millson, “The Symplectic Geometry of Polygons in Euclidean Space,” *Journal of Differential Geometry* 44 (1996), 479–513. [DOI](https://doi.org/10.4310/jdg/1214459218).
7. Nicolas Boumal, *An Introduction to Optimization on Smooth Manifolds*, Cambridge University Press, 2023. [著者公開ページ](https://www.nicolasboumal.net/book/).
8. P.-A. Absil, R. Mahony, and R. Sepulchre, *Optimization Algorithms on Matrix Manifolds*, Princeton University Press, 2008. [著者公開ページ](https://sites.uclouvain.be/absil/amsbook/).
9. Larry Armijo, “Minimization of Functions Having Lipschitz Continuous First Partial Derivatives,” *Pacific Journal of Mathematics* 16 (1966), 1–3. [DOI](https://doi.org/10.2140/pjm.1966.16.1).
10. Herbert Edelsbrunner, David Letscher, and Afra Zomorodian, “Topological Persistence and Simplification,” *Discrete & Computational Geometry* 28 (2002), 511–533. [DOI](https://doi.org/10.1007/s00454-002-2885-2).
11. [HomCloud 公式ドキュメント](https://homcloud.dev/en/).
12. Ippei Obayashi, Takenobu Nakamura, and Yasuaki Hiraoka, “Persistent Homology Analysis for Materials Research and Persistent Homology Software: HomCloud,” 2021. [arXiv](https://arxiv.org/abs/2112.03610).
13. David Cohen-Steiner, Herbert Edelsbrunner, and John Harer, “Stability of Persistence Diagrams,” *Discrete & Computational Geometry* 37 (2007), 103–120. [DOI](https://doi.org/10.1007/s00454-006-1276-5).
14. Frédéric Chazal, Vin de Silva, and Steve Oudot, “Persistence Stability for Geometric Complexes,” *Geometriae Dedicata* 173 (2014), 193–214. [arXiv](https://arxiv.org/abs/1207.3885).
15. Harish Chintakunta, Thanos Gentimis, Rocío González-Díaz, María-José Jiménez, and Hamid Krim, “An Entropy-Based Persistence Barcode,” *Pattern Recognition* 48 (2015), 391–401. [DOI](https://doi.org/10.1016/j.patcog.2014.06.023).
16. Nieves Atienza, Rocío González-Díaz, and Manuel Soriano-Trigueros, “On the Stability of Persistent Entropy and New Summary Functions for Topological Data Analysis,” *Pattern Recognition* 107 (2020), 107509. [DOI](https://doi.org/10.1016/j.patcog.2020.107509).
17. Yuriy Mileyko, Sayan Mukherjee, and John Harer, “Probability Measures on the Space of Persistence Diagrams,” *Inverse Problems* 27 (2011), 124007. [DOI](https://doi.org/10.1088/0266-5611/27/12/124007).
18. KnotInfo, “Grid Diagrams.” [データと定義](https://knotinfo.org/descriptions/grid_notation.html).
19. Wutichai Chongchitmate and Lenhard Ng, “An Atlas of Legendrian Knots,” *Experimental Mathematics* 22 (2013), 26–37. [データ配布ページ](https://sites.math.duke.edu/~ng/atlas/), [arXiv](https://arxiv.org/abs/1010.3997).
20. Wolfgang Kabsch, “A Discussion of the Solution for the Best Rotation to Relate Two Sets of Vectors,” *Acta Crystallographica Section A* 34 (1978), 827–828. [DOI](https://doi.org/10.1107/S0567739478001680).
21. Nicholas Metropolis, Arianna W. Rosenbluth, Marshall N. Rosenbluth, Augusta H. Teller, and Edward Teller, “Equation of State Calculations by Fast Computing Machines,” *Journal of Chemical Physics* 21 (1953), 1087–1092. [DOI](https://doi.org/10.1063/1.1699114).
22. Scott Kirkpatrick, C. Daniel Gelatt Jr., and Mario P. Vecchi, “Optimization by Simulated Annealing,” *Science* 220 (1983), 671–680. [DOI](https://doi.org/10.1126/science.220.4598.671).
