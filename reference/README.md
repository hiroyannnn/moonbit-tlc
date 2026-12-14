# 「Aが予約済みでもBが予約できる」を3通りに書く

レビューで確認する点は2つあります。Bの予約はAもBも未予約のときだけ可能か。予約後にAの値をどう扱うか。

| 仕様 | 正しい条件 | 故障を入れた条件 | Aの値 |
| --- | --- | --- | --- |
| [MoonBit](../examples/booking/model.mbt) | `(BookB, false, false)` | `(BookB, _, false)` | 故障版で `a: s.a` として既存の予約を残す |
| [TLA+](Booking.tla) | `~a /\ ~b` | `~b` | `UNCHANGED a` |
| [Quint](booking.qnt) | `not(a) and not(b)` | `not(b)` | `a' = a` |

MoonBit では `match (event, s.a, s.b)` の順を確認してから、[故障版の分岐](../examples/booking/broken.mbt)を読みます。条件を緩めても `a: false` のままなら、BがAの予約を消してしまい、二重予約の不変条件だけでは検出できません。そこで [テスト](../examples/booking/model_wbtest.mbt) では正しい版との差が全16通りのうちちょうど1通りであり、その遷移先が両者とも予約済みであることも確認します。

手書き TLA+ と Quint は、条件に変数名があるため、消えた `a` を追いやすくなります。TLA+ は維持する変数を `UNCHANGED` で表し、Quint は更新後の値を式に書きます。MoonBit は同じ分岐を単体テストや反例の再生から直接呼べます。どの記法でも、初手の2択と到達先を確認すると条件の読み違いに気づけます。

## 独立した検査と比較の手順

`./scripts/verify.sh` は手書きの [Booking.cfg](Booking.cfg) と [Booking.tla](Booking.tla) を TLC に渡して、生成版と操作名付きのグラフを照合します。手書き版の変数は `a` と `b` で、生成した状態IDや真理値表を使いません。

[Quint の公式 FAQ](https://quint.sh/faq) が説明するように、Quint は TypeScript や関数型言語の構文に着想を得た独立した仕様記述言語です。ここでは同じ予約規則を別の記法でレビューするために使います。Quint は本体にも CI にも不要です。

リポジトリ直下での任意の比較手順です。Node.js 23.8.0、npm 11.4.1、Quint 0.35.0 で動作を確認しました。

```sh
npm install --prefix .local/quint --ignore-scripts --no-audit --no-fund --save-exact @informalsystems/quint@0.35.0
.local/quint/node_modules/.bin/quint typecheck reference/booking.qnt
.local/quint/node_modules/.bin/quint run reference/booking.qnt \
  --backend=typescript --invariant=noDoubleBooking --seed=42 --max-samples=100 --max-steps=8
```

正しい版ではこの条件で違反は出ません。`bookB` だけの条件を上の表のように `not(b)` にすると、同じ設定で違反が見つかります。これはサンプルを生成するシミュレーションです。今回の到達状態の照合には TLC の探索結果を使います。

[Quint CLI](https://quint.sh/docs/quint) には型検査や実行のオプションがあり、[モデルベーステストの公式ガイド](https://quint.sh/docs/model-based-testing) ではモデルの操作列をアプリ側で試す方法も紹介されています。moonbit-tlc v0.1 の再生先は MoonBit の仕様です。
