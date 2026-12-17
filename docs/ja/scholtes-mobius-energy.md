# Scholtes の離散 Möbius エネルギー

[English](../scholtes-mobius-energy.md) · [日本語の文書一覧](index.md)

コード中の `scholtes` が計算する目的関数を定義し、実装した式と文献上の結果の範囲を示す。比較用の目的関数は [Fukuhara 型エネルギー](fukuhara-type-energy.md)、制約と更新則は [閉等辺多角形上の最適化](manifold-optimization.md) を参照。

## 定義

$N$ 頂点の等辺閉多角形を $p=(v_0, \ldots, v_{N-1})$, 共通辺長を $h$ とする。Scholtes [1, 式 (2)] の離散 Möbius エネルギーは

```math
E_{\mathrm{disc}}(p)
=\sum_{i\ne j}
\left(
\frac{1}{\lVert v_i-v_j\rVert^2}
-\frac{1}{d_p(v_i,v_j)^2}
\right)h^2,
```

である。ここで、多角形に沿う短い方の距離は

```math
d_p(v_i,v_j)=h\min\{|i-j|,N-|i-j|\}
```

とする。実装では各順序なし頂点対を一度だけ走査し、順序付き二重和と一致するよう各項を 2 倍する。

## Fukuhara 型との関係

本実装の指数 2 の Fukuhara 型エネルギーを

```math
E_{N,2}(p)=\frac12\sum_{i\lt j}\frac{1}{\lVert v_i-v_j\rVert^2}
```

と書くと、固定した $N$ と $h$ に対して

```math
E_{\mathrm{disc}}(p)=4h^2E_{N,2}(p)-C_N,
\qquad
C_N=2\sum_{i\lt j}
\frac{1}{\min\{|i-j|,N-|i-j|\}^2}
```

が成り立つ。したがって、同じ閉等辺多角形上では両者の勾配方向は正の定数倍を除いて一致する。ただし、記録するエネルギー値と時間尺度は異なる。コードはこの恒等式で勾配を計算し、値の式は Python 側でも独立に照合する。

## 実行

Scholtes モデルは指数 2 に固定している。

```sh
make knot-energy-flow \
  ENERGY_FLOW_MODEL=scholtes \
  ENERGY_FLOW_EXPONENT=2
```

Python の入口でも `--energy scholtes --exponent 2` を指定できる。引数を省略した場合も Scholtes モデルを使う。

## 文献上の結果と本実装の保証

Scholtes [1] は、この離散エネルギーの滑らかな Möbius エネルギーへの $\Gamma$ 収束と、等辺 $N$ 角形全体での一意な大域最小元が正 $N$ 角形であることを示した。

本実装の有限回の射影勾配法について、大域最小元や局所最小元への収束は主張しない。結び目型について保証するのも原論文の極限結果ではなく、各受理ステップで調べる非隣接辺の離隔下界である。

## 参考文献

1. Sebastian Scholtes, “Discrete Möbius Energy,” *Journal of Knot Theory and Its Ramifications* 23 (2014), 1450045. [DOI](https://doi.org/10.1142/S021821651450045X), [arXiv](https://arxiv.org/abs/1311.3056).
