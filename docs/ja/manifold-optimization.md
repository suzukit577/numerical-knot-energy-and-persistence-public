# 閉等辺多角形上の最適化

[English](../manifold-optimization.md) · [日本語の文書一覧](index.md)

折れ線結び目のエネルギー最小化を、閉等辺多角形の空間上の制約付き最適化として定式化する。ここでは、配置空間、接空間、現在の更新則、結び目型を保つための採否条件を分けて説明する。ファイルとの対応は [モジュール責務](module-guide.md) を参照。

## 配置空間

頂点を $v_0, \ldots, v_{N-1}\in\mathbb{R}^3$, 巡回的な辺ベクトルを

```math
e_i=v_{i+1\bmod N}-v_i
```

とする。共通辺長を $\ell\gt 0$ に固定した閉多角形の配置空間は

```math
\mathcal{P}_{N,\ell}
=
\left\{
(e_0,\ldots,e_{N-1})\in(S^2_{\ell})^N
\mathrel{\Big|}
\sum_{i=0}^{N-1}e_i=0
\right\}
```

である。辺座標では平行移動の自由度が消える。頂点ラベルと空間内の向きは残す。

積多様体 $(S^2_{\ell})^N$ の次元は $2N$. 閉路条件を与える写像 $F(e)=\sum_i e_i$ の微分は

```math
\mathrm{D}F_e(z)=\sum_{i=0}^{N-1}z_i,
\qquad
\langle z_i,e_i\rangle=0.
```

すべての辺が同一直線上にある場合を除けば $\mathrm{D}F_e$ は全射になる。したがって、非共線配置の近傍では $\mathcal{P}_{N,\ell}$ は次元 $2N-3$ の滑らかな多様体である。固定辺長多角形のモジュライ空間については Kapovich–Millson [1] を参照。

## 接空間への直交射影

$e\in\mathcal{P}_{N,\ell}$ における接空間は

```math
T_e\mathcal{P}_{N,\ell}
=
\left\{
z=(z_i)_{i=0}^{N-1}
\mathrel{\Big|}
\langle z_i,e_i\rangle=0,
\quad
\sum_{i=0}^{N-1}z_i=0
\right\}.
```

周囲の積計量を使う。単位辺ベクトルを $u_i=e_i/\ell$, $P_i=I-u_i u_i^{\mathsf T}$ とする。辺座標の周囲勾配 $g_i$ を接空間へ射影したベクトルは

```math
z_i=P_i(g_i-\lambda),
\qquad
\left(\sum_i P_i\right)\lambda=\sum_iP_i g_i
```

で求められる。`EquilateralPolygonManifold` は右の 3 次元線形系を Eigen の `FullPivLU` で解く。階数が不足する共線配置またはその近傍では、信頼できる射影を作れないため失敗として返す。

この構成は、周囲勾配を接空間へ射影してリーマン勾配を得る標準的な考え方に沿う [2, 3]。エネルギー値と周囲勾配は目的関数クラス、接空間射影は多様体クラスが担当する。

## 制約を戻す写像

接ベクトル $\eta\in T_e\mathcal{P}_{N,\ell}$ に対して $a_i=e_i+\eta_i$ と置く。現在の実装では $\lambda\in\mathbb{R}^3$ を

```math
\Phi(\eta,\lambda)
=\sum_i \ell\frac{a_i-\lambda}{\lVert a_i-\lambda\rVert}=0
```

から求め、局所写像

```math
R_e(\eta)_i
=\ell\frac{e_i+\eta_i-\lambda(\eta)}
{\lVert e_i+\eta_i-\lambda(\eta)\rVert}
```

を使う。各辺長は定義から $\ell$, 閉路条件は $\Phi=0$ から従う。非共線配置では

```math
\mathrm{D}_{\lambda}\Phi(0,0)
=-\sum_i (I-u_i u_i^{\mathsf T})
```

が正則なので、陰関数定理により原点近傍の $\lambda(\eta)$ が定まる。ここで $z\in T_e\mathcal{P}_{N,\ell}$ について $\sum_i z_i=0$ かつ $(I-u_i u_i^{\mathsf T})z_i=z_i$ である。このとき $\Phi(tz,\lambda(tz))=0$ を $t=0$ で微分すると $\mathrm{D}\lambda(0)[z]=0$, したがって

```math
R_e(0)=e,
\qquad
\mathrm{D}R_e(0)[z]=z
```

となる。よって、非共線配置の十分小さい近傍ではリーマン最適化でいうレトラクションの一階条件を満たす [2, 3]。実装は $3$ 次元の乗数方程式を減衰 Newton 法で解き、残差が減らない候補や特異な線形系を棄却する。有限精度の確認として、制約残差に加えて $\{R_e(hz)-e\}/h\to z$ を数値検査する。

入力を最初に等辺化するときだけは、辺長球面への正規化と閉路部分空間への射影を交互に行う。この前処理はレトラクションではないため、一回ごとに自己交差の安全条件を検査する。最適化中の候補生成とは区別している。

## 現在の更新則

### 最急降下法

`ProjectedGradientDescent` の一回の更新は次のとおり。

1. 周囲勾配を接空間へ射影し、負の勾配方向を作る。
2. 最初の辺変位が目標辺長の約 5% になるよう初期刻み幅を選ぶ。
3. レトラクションで候補を制約多様体へ戻す。
4. 制約誤差、型保存の安全条件、目的関数の厳密な減少を検査する。
5. どれかを満たさなければ刻み幅を半分にし、最大 50 回試す。

射影勾配を $g_k$ とする。停止条件は

```math
\lVert g_k\rVert
\le \max\{\mathtt{atol},\mathtt{rtol}\lVert g_0\rVert\}
```

で、`--gradient-tolerance` が $\mathtt{atol}$, `--relative-gradient-tolerance` が $\mathtt{rtol}$ である。既定値はそれぞれ $10^{-8}$ と $0$ なので、既定動作は従来の絶対閾値と同じである。停止前に上限へ達した場合は `maximum_iterations`、安全な候補を作れない場合は `step_rejected` として、勾配停止と区別する。この条件は局所最小性や収束率を保証しない。

刻み幅を縮めながら受理可能な候補を探す考え方は、標準的なバックトラッキング直線探索に対応する [2, 3]。ただし、現在の受理条件は

```math
E(v_{k+1})\lt E(v_k)
```

だけであり、勾配と刻み幅に比例する十分減少を要求しない。したがって、Armijo [4] の十分減少条件を実装しているとは呼ばない。収束定理も主張しない。

比較用の `fixed-step` 規則では、指定した刻み幅を半減せずに 1 回だけ試す。目的関数の増加は棄却理由にしないが、レトラクションと型保存の条件は `gradient-descent` と同じく課す。これは修論時の固定刻み法と考え方を比較するための実装であり、制約回復と安全検査が異なるため当時の C 実装そのものではない。

### 非線形共役勾配法

`RiemannianConjugateGradient` は Polak–Ribière+（PR+）方向を使う。前回点の勾配 $g_{k-1}$ と方向 $d_{k-1}$ は、現在点の接空間への直交射影をベクトル輸送 $\mathcal{T}$ として移す。係数と方向は

```math
\beta_k
=\max\left\{0,
\frac{\langle g_k,g_k-\mathcal{T}g_{k-1}\rangle}
{\langle g_{k-1},g_{k-1}\rangle}
\right\},
\qquad
d_k=-g_k+\beta_k\mathcal{T}d_{k-1}
```

である。内積 $\langle g_k, d_k\rangle$ が負でなければ履歴を捨て、方向を $d_k=-g_k$ へ戻して再始動する。刻み幅 $\alpha$ は

```math
E(R_{e_k}(\alpha d_k))
\le E(e_k)+c_1\alpha\langle g_k,d_k\rangle,
\qquad c_1=10^{-4}
```

という Armijo 条件 [4]、制約残差、型保存条件をすべて満たすまで半減する。この有限精度実装について、大域収束や収束率は主張しない。

### 焼きなまし法

`SimulatedAnnealing` は各辺に独立な標準 Gaussian ベクトルを生成し、全体を現在点の接空間へ射影して提案方向を作る。`mt19937_64` の上位 53 bit から一様乱数を直接構成し、Box–Muller 変換で Gaussian 乱数を作るため、C++ 標準ライブラリの分布実装には依存しない。最大辺変位が共通辺長の指定割合になるよう尺度を決め、同じレトラクションと型保存条件を通す。エネルギー差を $\Delta E$, 温度を $T$ とすると、候補の受理確率は

```math
\min\{1,\exp(-\Delta E/T)\}
```

である [5, 6]。温度は受理・棄却にかかわらず $T_{k+1}=qT_k$ で下げる。`--initial-temperature-scale` が正なら、予備提案 16 個の $|\Delta E|$ の中央値に指定係数を掛けて $T_0$ を決める。既定の $0$ では `--initial-temperature` の絶対値をそのまま使う。

最大更新試行数は `(frames - 1) * steps_per_frame` である。`iteration` は停止判定を含む試行数、`accepted_step` は実際に受理した更新数を表す。

## 結び目型の監視

$\mathcal{P}_{N,\ell}$ は自己交差する多角形も含む。非隣接辺が交わる配置の集合を $\Sigma$ とすると、埋め込まれた多角形は

```math
\mathcal{P}^{\mathrm{emb}}_{N,\ell}
=\mathcal{P}_{N,\ell}\setminus\Sigma
```

に属する。この空間内の連続経路では、始点と終点のアンビエント・イソトピー型が一致する。

更新前の非隣接辺間距離を $c$, 最大頂点変位を $d$ とする。対応頂点を直線補間すると、各辺の移動量は $d$ 以下なので、補間中の非隣接辺間距離は $c-2d$ 以上である。この下界が正で、候補自体の離隔距離も正の場合だけ更新を受理する。

この検査は、入力の結び目型を同定しない。線分距離は四つの端点–線分候補と内部停留点から求める。ほぼ平行な辺対では、一方を平行な代理線分へ置き換え、代理距離から Hausdorff 誤差と丸め余裕を引いた値だけを安全判定に使う。診断用の距離と保守的下界を分け、近退化時の過大評価を避ける。ただし、これは倍精度と明示した丸め余裕に基づく数値検査であり、区間演算による形式認証ではない。

## 最適化と型保存の境界

どの最適化法でも、エネルギーに関する採否と自己交差に関する棄却は分ける。本プロジェクトの二つのエネルギーは頂点対の和であり、辺の内部同士を直接反発させない。したがって、自己交差を防ぐ責務は `TopologyGuard` にある。レトラクションが返す経路そのものを型保存の根拠にはせず、更新前後の頂点を直線補間した別の経路に正の離隔下界を与える。

## 実装と検査

| 数学的役割 | C++ 実装 | 主な検査 |
| --- | --- | --- |
| 目的関数と周囲勾配 | `ScholtesMobiusEnergy`、`FukuharaEnergy` | 有限差分方向微分 |
| 接空間とレトラクション | `EquilateralPolygonManifold` | 直交条件、閉路残差、辺長誤差、一次条件 |
| 最急降下 | `ProjectedGradientDescent` | 目的関数の減少、勾配停止 |
| 共役勾配 | `RiemannianConjugateGradient` | Armijo 条件、再始動、制約残差 |
| 焼きなまし | `SimulatedAnnealing` | seed 再現性、温度、制約残差 |
| 埋め込みの監視 | `SegmentClearanceGuard` | 離隔距離、補間下界 |

## 参考文献

1. Michael Kapovich and John J. Millson, “The Symplectic Geometry of Polygons in Euclidean Space,” *Journal of Differential Geometry* 44 (1996), 479–513. [DOI](https://doi.org/10.4310/jdg/1214459218).
2. P.-A. Absil, R. Mahony, and R. Sepulchre, *Optimization Algorithms on Matrix Manifolds*, Princeton University Press, 2008. [著者公開ページ](https://sites.uclouvain.be/absil/amsbook/).
3. Nicolas Boumal, *An Introduction to Optimization on Smooth Manifolds*, Cambridge University Press, 2023. [著者公開ページ](https://www.nicolasboumal.net/book/).
4. Larry Armijo, “Minimization of Functions Having Lipschitz Continuous First Partial Derivatives,” *Pacific Journal of Mathematics* 16 (1966), 1–3. [DOI](https://doi.org/10.2140/pjm.1966.16.1).
5. Nicholas Metropolis, Arianna W. Rosenbluth, Marshall N. Rosenbluth, Augusta H. Teller, and Edward Teller, “Equation of State Calculations by Fast Computing Machines,” *Journal of Chemical Physics* 21 (1953), 1087–1092. [DOI](https://doi.org/10.1063/1.1699114).
6. Scott Kirkpatrick, C. Daniel Gelatt Jr., and Mario P. Vecchi, “Optimization by Simulated Annealing,” *Science* 220 (1983), 671–680. [DOI](https://doi.org/10.1126/science.220.4598.671).
