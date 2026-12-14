# Cauchy 二窓の最適間隔を再現する

等しい半値半幅 $\tau$ をもつ二つの Cauchy 時間窓に、面積の合計が 1 になるよう重みを配る。右窓の重み $p$ が $2/5$ から $3/5$ のどこにあっても、二窓を一緒に動かしたときの位置 Fisher 情報ができるだけ小さくなるように中心を置く。半間隔を $0$ から $2\tau$ まで選べるとき、最適な半間隔は約 $0.9637\tau$、二つの中心間の距離はその 2 倍である。[本文 §3](edition/PAPER.md#sec-3)・[表1](edition/PAPER.md#table-1)

## 表を作る

配布物を展開し、この README と `claims.json` が並ぶ `public/` を作業ディレクトリにする。同じ版に含まれる `claims.json` と `answers.json` は問題と正解、`data/` は表の原値・出典・入力の指紋、`edition/PAPER.md` は定義と証明を収めた読者稿である。表を生成する道具は `reader/` にある。

Python 3.12 と標準ライブラリを使う。親ディレクトリに書き込み権限が必要である。出力先は配布物の外に置き、生成前は `../reader-out`、`../numbers-out`、`../edition-out`、`../tables-out` をそれぞれ空か未作成にする。入力と出力には実ディレクトリを使う。次の各組の一行目で生成し、二行目で再計算して保存済みの表と照合する。

```sh
python3 -B reader/entry.py reader --tree . --out ../reader-out
python3 -B reader/entry.py reader --tree . --out ../reader-out --verify-only
python3 -B reader/entry.py numbers --tree . --out ../numbers-out
python3 -B reader/entry.py numbers --tree . --out ../numbers-out --verify-only
python3 -B reader/entry.py edition --tree . --out ../edition-out
python3 -B reader/entry.py edition --tree . --out ../edition-out --verify-only
python3 -B reader/generate.py --tree . --out ../tables-out
python3 -B reader/generate.py --tree . --out ../tables-out --verify-only
```

| 個別の出力 | 読み方 |
|---|---|
| `../reader-out/reader.tsv` | `quantity` で等幅の最適半間隔（`d_min`）や設計値（`I_min`）を選ぶ。`lower` と `upper` は有理包囲の端点で、固定半間隔の三行では両端が等しく厳密値を表す。 |
| `../numbers-out/numbers.tsv` | `quantity` と `parameter` の組で表1〜3の掲載値を引く。`unit` で単位、`kind` で包囲・有限精度の求積などの区別を確認し、`display` を読む。 |
| `../numbers-out/sections.tsv` | `epsilon` で五断面 $-1/100,-1/200,0,1/200,1/100$ の一つを選び、同じ候補（`candidate`）と計算精度（`digits`）の行で、端点重みの元積分 `I_2/5` と `I_3/5` を比較する。 |
| `../edition-out/edition.tsv` | 本文の文献番号を `reference` で引く。`title` は出典名、`version` は参照版、`equations` は参照式の番号、`equation_count` はその件数、`urls` は参照先である。 |

一括生成先 `../tables-out/` にはこの四つの TSV が同じファイル名で並ぶ。照合が一致すると終了値は 0 になる。

本文の表3は、大半径 $h$ と小半径 $h/2$ の各組について、等幅設計からの変位の絶対値の商を第3列に、最小最大損失の商を第4列に示す。`numbers.tsv` では大半径 $h$ を `parameter` で選ぶ。たとえば `1/100` なら、小半径は $1/200$ で、`shift-ratio` と `loss-ratio` の二行の `display` がそれぞれ $2.30457029$ と $5.31142442$ になる。最初の組の変位比は $0.00012584982612985/0.000054608803440062$、損失比は $(3.5715992810191\times10^{-9})/(6.7243718463456\times10^{-10})$ からこの表示値に丸まる。残る二組の大半径は $1/200$ と $1/400$ である。自分の計算と照合するときは、各半径で §7 の定義から $|d_h-d_0|$ と $R(h)$ を求め、大半径側を小半径側で割ってから小数第8位に丸める。[表3](edition/PAPER.md#table-3)

## 正解と比べる

まず `claims.json` で問題の ID を選び、固定した入力、どの変数をどの順に最適化するか、保証域を読む。次に `answers.json` の同じ ID を開き、自分の結果の単位と達成集合をそろえる。区間で与えた正解は、有理端点と開閉を保って比較する。例えば表1の等幅解は $0.963718403\le d_*\le0.963718404$ として読む。五断面の求積値は指定点での数値比較に使い、連続帯での結論とその証明は本文で確認する。

## 設計と物理量の範囲

中心は $-\tau d,+\tau d$、無次元半間隔は $0\le d\le2$。幅を変える場合の半値半幅は左が $\tau(1-\varepsilon)$、右が $\tau(1+\varepsilon)$ で、$|\varepsilon|\le1/100$ とする。無次元密度 $f$ に対して計算するのは共通移動の位置情報 $I_\varepsilon(d,p)=\int f'(x)^2/f(x)\,dx$ である。各幅で $p\in[2/5,3/5]$ にわたる最大を取り、それを $d$ で最小化する。等幅で重みの範囲を変える例は、対称区間 $[q,1-q]$（$39/100\le q\le41/100$）と平行移動した区間 $[2/5+s,3/5+s]$（$|s|\le1/50$）を扱う。幅を知る前に半間隔を共用する問題では、同じ幅での最適値を引いた損失を比較する。幅帯の半径は $0<h\le1/100$、等損失点の一意性は幅別最適半間隔の区間 $[D(h),D(0)]$ 内、剰余を定数つきで示す局所評価は $0<h\le10^{-5}$ が対象である。箱外への拡張は未検証である。[本文 §7](edition/PAPER.md#sec-7)

自然単位で、平坦な $1+1$ 次元 Minkowski 時空の質量ゼロ自由実スカラー場を考える。慣性世界線上で真空正規順序のエネルギー密度を、固定した窓 $g(t)=\tau^{-1}f(t/\tau)$ で平均する。規格化した状態を、正エネルギー真空表現の有限エネルギーの核と平均の二次形式の閉包に取る。核上では左右の応力期待値が滑らかで絶対可積分とする。このとき $I[g]=\tau^{-2}I_\varepsilon(d,p)$ で、平均の状態下限は両成分の和で $-I[g]/(24\pi)$、片方で $-I[g]/(48\pi)$ となる。下限に近づく列は固定窓ごとに選ぶ。一般の状態域への拡張は未決である。[本文 §9](edition/PAPER.md#sec-9)

固定窓の量子エネルギー不等式を与えた Flanagan、Fewster と Hollands、混合の凸性を扱った Bobkov、Chistyakov、Götze [3]、Cauchy の対数積分を与えた Chyzak と Nielsen [4] に感謝する。Kharazmi と Balakrishnan の文献 [5] は公開抄録までを確認し、刊行本文は未読である。結果の重複と優先権は未判定である。[関連研究](edition/PAPER.md#sec-8)・[参考文献](edition/PAPER.md#references)
