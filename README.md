# moonbit-tlc

[![CI](https://github.com/hiroyannnn/moonbit-tlc/actions/workflows/ci.yml/badge.svg)](https://github.com/hiroyannnn/moonbit-tlc/actions/workflows/ci.yml)

Write a finite state machine in ordinary MoonBit, check it with TLC, then replay a counterexample through the same MoonBit function.

## 1コマンドで二重予約を再現する

このブランチをクローンするか ZIP を展開し、`moon.mod` のあるディレクトリで実行します。Apple Silicon の macOS または Linux x86-64 で、Python 3.12、Java 17、curl、tar を用意してください。

```sh
./scripts/demo.sh
```

初回はインターネット接続が必要です。[固定した SHA-256](toolchain.json) を照合して MoonBit と TLA+ Tools を `.tools/` に展開します。再実行では同じツールを再利用します。システムやシェルの設定は変更しません。

1. 正常版は `PASS`。到達3状態、操作名付き4遷移を確認できます。
2. 故障版は `FAIL` が期待値です。TLC が `BookA → BookB` を見つけ、MoonBit が同じ操作列で二重予約を再現します。

最後に **`Demo passed.`** が出ればデモは成功です。反例は `out/demo/broken/trace.json` に残ります。検査の失敗、予想と違う反例、再生の不一致はデモのエラーになります。

[初回プレビュー v0.1.0](https://github.com/hiroyannnn/moonbit-tlc/releases/tag/v0.1.0) の配布物にはこのコマンドが含まれません。そちらでは[リリースの手順](https://github.com/hiroyannnn/moonbit-tlc/blob/v0.1.0/README.md#quick-start)を使ってください。

## 検査する仕様

**最後の1席を、AとBの両方に売ってしまう操作順はあるか。** [予約の仕様](examples/booking/model.mbt)を通常の `moon check` と `moon test` にかけ、同じ `step` から TLA+ を生成して TLC で調べます。アプリの実装言語には依存しません。

```moonbit
pub fn step(s : State, event : Event) -> State? {
  match (event, s.a, s.b) {
    (BookA, false, false) => Some({ a: true, b: false, })
    (BookB, false, false) => Some({ a: false, b: true, })
    (CancelA, true, _) => Some({ a: false, b: s.b, })
    (CancelB, _, true) => Some({ a: s.a, b: false, })
    _ => None
  }
}

pub fn no_double_booking(s : State) -> Bool {
  !(s.a && s.b)
}
```

1回の `step` が1つの原子的な操作です。`None` は選べない操作を表します。空席なら `BookA` と `BookB` の両方を探索します。

## Quick start

Python 3.12、Java 17、Git、curl、tar を使います。次の手順は Apple Silicon の macOS と Linux x86-64 用です。初回は公式配布物をダウンロードし、[固定した SHA-256](toolchain.json) を検証して `.tools/` に展開します。シェルの設定ファイルは変更しません。

```sh
git clone https://github.com/hiroyannnn/moonbit-tlc.git
cd moonbit-tlc
python3 scripts/setup.py --moon
export MOON_HOME="$PWD/.tools/moon" PATH="$PWD/.tools/moon/bin:$PATH"

moon check
moon test
python3 -m moonbit_tlc check examples/booking/correct
```

```text
out/correct  4 states x 4 events
PASS  no_double_booking  3 reachable states, 4 labelled transitions
```

既に `moonc v0.10.13+cbb11c36f` があれば `python3 scripts/setup.py` で TLA+ Tools 1.7.4 だけを取得できます。その場合は上の `export` も省けます。新しいシェルでローカル版を使うときはリポジトリ直下で `export` を再実行してください。

## 1行の変更から反例を得る

[故障版](examples/booking/broken.mbt)では、Bの予約時にAが既に予約しているかを調べず、Aの予約をそのまま残します。

```diff
-    (BookB, false, false) => Some({ a: false, b: true, })
+    (BookB, _, false) => Some({ a: s.a, b: true, })
```

```sh
python3 -m moonbit_tlc check examples/booking/broken
```

```text
out/broken  4 states x 4 events
FAIL  no_double_booking
  0  initial  {"a": false, "b": false}
  1  BookA  {"a": true, "b": false}
  2  BookB  {"a": true, "b": true}  VIOLATION
MoonBit replay matched every step. Saved out/broken/trace.json
```

この例では終了コード **1** が期待値です。`check` は TLC の出力から操作列を読み、MoonBit の初期状態から同じ関数で再生します。途中の状態、操作名、不変条件の判定も照合します。保存した反例だけで再検証する場合は Java が不要です。

```sh
python3 -m moonbit_tlc replay examples/booking/broken out/broken/trace.json
```

同じファイルを `examples/booking/correct` に渡すと、2手目の `BookB` が拒否されます。`check` は検査成功で **0**、再生まで確認した違反で **1**、ツールや入力のエラーで **2** を返します。`replay` は違反を再現できたら **0**、不一致やエラーなら **2** です。

## 手書きの TLA+ と照合する

```sh
./scripts/verify.sh
```

整形、型検査、MoonBit のテスト、CLI の結合テストをまとめて実行します。[結合テスト](tests/test_cli.py)では独立に書いた [Booking.tla](reference/Booking.tla) と生成版をそれぞれ TLC に渡します。両方の DOT 出力を `(a, b)` に戻し、初期状態、到達状態の集合、操作名付き遷移の集合を比較します。

| 遷移前 (a, b) | 操作 | 遷移後 (a, b) |
| --- | --- | --- |
| (false, false) | BookA | (true, false) |
| (false, false) | BookB | (false, true) |
| (true, false) | CancelA | (false, false) |
| (false, true) | CancelB | (false, false) |

[MoonBit・手書き TLA+・Quint で、同じ変更をレビューする](reference/README.md)

## 自分のモデルを試す

[整数カウンター](examples/counter/main.mbt)は、独立した最小の例です。リポジトリ直下で実行します。

```sh
python3 -m moonbit_tlc check examples/counter
cp -R examples/counter examples/my_model
python3 -m moonbit_tlc generate examples/my_model
```

1. `examples/my_model/main.mbt` で状態型、イベント型、初期状態、遷移関数、不変条件を定義します。`init` は MoonBit の初期化用の名前なので、例では関数を `initial` と呼び、`init: initial` と渡しています。
2. `@tlc.run` に全状態と全イベントを列挙します。状態は `Eq` と `ToJson` を実装し、異なる状態は異なる JSON 値にします。イベントには引数のない `enum` と `derive(Eq, ToJson)` が使えます。イベント名と不変条件名には `[A-Za-z_][A-Za-z_0-9]*` を使います。
3. `main_wbtest.mbt` を自分の規則に合わせて書き換え、`moon test` と `python3 -m moonbit_tlc check examples/my_model` を実行します。モデルは実行されるので信頼できるコードだけを使い、標準出力は `@tlc.run` 用に空けてください。

## 生成物と検査範囲

[MoonBit の共通処理](model.mbt)が各状態で不変条件を1回、全状態と全イベントの組で `step` を1回ずつ評価します。[Python 標準ライブラリのドライバー](moonbit_tlc)が表から TLA+ を組み立て、TLC を実行します。MoonBit ソースの解析や前処理はありません。

`generate` と `check` は `out/<パッケージ末尾名>/` を使います。`-o DIR` でも指定できます。同じ出力先を再利用すると前回の生成物を置き換えるため、残したい反例は別の場所に保存してください。

| ファイル | 内容 |
| --- | --- |
| `table.json` | 状態IDと値、イベント名、初期ID、不変条件の真偽、遷移先の表。`null` は選択不可 |
| `Model.tla`, `Model.cfg` | `Init`、操作ごとの `Act_*`、その論理和 `Next`、不変条件 `Inv_*`、検査設定 |
| `tlc.log`, `graph.dot` | TLC の実出力。違反時には探索が途中で止まる |
| `graph.json` | 成功時の到達状態IDと `[遷移前ID, 操作名, 遷移後ID]` |
| `trace.json` | 違反時の不変条件名、操作、各状態と判定 |

予約の表には到達不能な二重予約を含む4状態があります。16通りの組をすべて評価し、違反先も保存します。実際に到達できる状態は TLC が初期状態から探索します。

- 有限で、副作用がなく、状態とイベントを固定すれば結果が一意になるモデルが対象です。ドメイン外の遷移先と重複は拒否します。書き忘れたイベントは自動検出できません。
- 全列挙は TLC 起動前に行い、状態IDの検索は線形です。小さなモデル向けです。TLC と MoonBit の各プロセスには120秒の上限があります。
- 終端を許すため、生成設定ではデッドロック検査を無効にしています。公平性、活性、実アプリとの一致、任意の規模での証明は対象外です。[MoonBit の `moon prove`](https://docs.moonbitlang.com/en/latest/language/verification.html) も使いません。
- [TLC](https://github.com/tlaplus/tlaplus/releases/tag/v1.7.4) の `-tool` と `-dump dot,actionlabels` の出力形式に依存します。Java のソケット作成を禁止した環境では TLC が起動できない場合があります。

[MIT License](LICENSE) · [依存ツールとライセンス](DEPENDENCIES.md)
