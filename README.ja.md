# CardputerZero App Manager

[English](README.md) / [日本語版 | Japanese](README.ja.md) / [CardputerZero 公式サイト(M5Stack)](https://docs.m5stack.com/en/CardputerZero)

![CardputerZero App Manager。ストアのアプリを SSH 経由でインストール・更新・削除するツール](docs/images/ogp.png)

[CardputerZero Store](https://cardputer.cc/#/apps) のアプリを、手元のパソコンから SSH 経由でインストール・一覧表示・更新・削除するツールです。ブラウザからもターミナルからも使えます。

## 必要なもの

- 手元のパソコン: Mac・Linux・Windows(WSL)
  - Python 3、`ssh`、`scp`、`curl`(Python の追加パッケージは不要)
  - Web 画面を使う場合は OpenSSH 8.4 以降
  - 動作を確認したのは Mac だけです。Linux と WSL は未確認です。WSL を使わない Windows では動かない見込みです
  - WSL で `.local` の名前に接続できないときは、IP アドレスを指定してください
- CardputerZero: SSH を有効にし、同じネットワークにつないでおく。使うユーザーに `sudo` の権限が必要

一度も接続したことがない実機には、先にターミナルで接続して相手を確認してください。

```bash
ssh ユーザー名@ホスト名
```

## ブラウザから使う

[![デモ動画を再生(約48秒)](docs/images/demo-thumbnail.png)](https://youtu.be/vq94tq5fFhw)

画像をクリックするとデモ動画(約48秒)を開きます。待ち時間は早送りし、ホスト名とユーザー名は差し替えています。

### 起動

```bash
./cz-install.py web --port 8080
```

`http://127.0.0.1:8080/` を開き、ホスト名・ユーザー名・パスワードを入力して **Connect** を押します。画面とターミナルのメッセージは英語です。終了は Ctrl-C です。

| タブ | できること |
| --- | --- |
| List | 入っているアプリの一覧と、更新の有無 |
| Install | ストアの全アプリを検索して、チェックしたものをインストール |
| Update | 選んだアプリ、またはすべてを更新 |
| Remove | 選んだアプリを削除(確認画面あり) |

List・Install・Update・Remove の一覧は、上の検索欄で絞り込めます。名前・コード・版・状態・パッケージ名に加えて、ストアの説明文・分類・作者・各言語の名前と要約が対象で、空白で区切るとすべての語を含むものだけを表示します。検索を変えてもチェックは残り、隠れている選択中のアプリも操作の対象です(件数を表示します)。

インストール・更新・削除では、画面の上に `Install 3/33` のような件数と、Finished・Failed・Skipped の内訳を表示します。同じ欄に、対象アプリの名前・バージョン・進捗の一覧が出ます。URL の解析中はその旨を表示します。削除できたアプリは、下の一覧からすぐに消えます。更新するものがなければ `No updates.` と表示します。

| 表示 | 意味 | 件数の区分 |
| --- | --- | --- |
| Done | インストール・更新・削除できた | Finished |
| Skip | 同じ版が導入済み(削除では、入っていない)。ダウンロードもしない | Skipped |
| Failed | できなかった。理由は Terminal output に出る | Failed |
| Not found / Invalid | ストアにないコード、または URL の書き方が違う | Failed |

接続中は5秒ごとに、通信状態(Online / Offline、応答時間)と本体の状態(バッテリー、CPU温度、空き容量、メモリ、Wi-Fi、稼働時間)を表示します。

実行中の出力は **Terminal output** を開くと見られます。

## ターミナルから使う

```bash
export CZ_HOST=ユーザー名@ホスト名
```

| コマンド | 内容 |
| --- | --- |
| `./cz-install.py urls.txt` | 一覧ファイルのアプリをインストール |
| `./cz-install.py list` | 入っているアプリを表示 |
| `./cz-install.py update` | 古いアプリをすべて更新 |
| `./cz-install.py update MTHF` | 指定したアプリを更新 |
| `./cz-install.py remove MTHF` | 削除(`--yes` で確認を省略) |
| `./cz-install.py status --watch 5` | 通信と本体の状態を5秒ごとに表示(`--watch` なしは1回) |

`--dry-run` を付けると、変更せずに対象を表示します。

一覧ファイルは1行に1件で、URL(`https://cardputer.cc/#/apps/MTHF`)か共有コード(`MTHF`)を書きます。`#` で始まる行は無視します。

## 画面の表示

右上の Theme で Auto(OS の設定に合わせる)・Light・Dark を切り替えられます。Terminal output の「Copy all」で、出力をまとめてコピーできます。

## Wi-Fi の対策

Wi-Fi の省電力が有効だと通信が固まることがあるため、インストール・更新・削除の間は `iw` で省電力を切り、終わったら元に戻します。本体の設定は恒久的には変えません。

## メモリ不足の対策

CardputerZero はメモリが少ないため、インストールと更新の間だけ、SD カードに 1GB のスワップ(`/var/cz-swap-tmp`)を作り、終わったら削除して元に戻します。SD カードの空きが 2GB 未満の場合は作りません。途中で電源が切れてファイルが残った場合は、次のインストールか更新で片付けます。

スワップや Wi-Fi の省電力オフを恒久化したい場合は、[DEVICE_SETUP.ja.md](DEVICE_SETUP.ja.md) を見てください。

## 切断されたとき

操作の途中で接続が切れると、自動で再接続します(最大5回)。終わっていないアプリを再開します。

インストールと削除の前には、毎回 `dpkg --configure -a` で途中で止まったインストールの後始末をします。最初から接続できない場合は、再試行せずに終了します。

## 困ったとき

| 表示や症状 | 対処 |
| --- | --- |
| `Run \`ssh user@host\` once in Terminal to trust this host.` | ターミナルで一度 `ssh` 接続して、相手を確認する |
| `Cannot use port 8080` | ほかのプログラムがポートを使っている。`--port` で別の番号にする |
| `Cannot reach the local server` | `web` を実行したターミナルで、サーバーが動いているか確認する |
| `apt-get was killed, most likely out of memory on the device` | 本体を再起動してやり直す。続く場合は [DEVICE_SETUP.ja.md](DEVICE_SETUP.ja.md) のスワップを検討する |
| 接続がたびたび固まる | [DEVICE_SETUP.ja.md](DEVICE_SETUP.ja.md) の手順で Wi-Fi の省電力を切る |

## 安全について

- Web 画面はツールを動かしているパソコンからしか開けません。
- パスワードはファイルに保存しません。ブラウザに記憶するのはホスト名とユーザー名だけです。
- ダウンロードしたファイルは SHA-256 を照合します。照合で分かるのはカタログの記載と同じことだけで、アプリの安全性は保証しません。アプリは管理者権限でインストールされます。
- 削除のとき、ほかのパッケージも一緒に消える場合は中止します。設定ファイルは残ります。

## ファイル構成

| ファイル | 役割 |
| --- | --- |
| `cz-install.py` | 起動用のスクリプト |
| `cz/cli.py` | コマンドの解釈 |
| `cz/web.py` | Web サーバー |
| `cz/catalog.py` | カタログの取得と指定の解釈 |
| `cz/inventory.py` | 実機に入っているものの確認 |
| `cz/installer.py` | インストールと更新 |
| `cz/remover.py` | 削除 |
| `cz/tasks.py` | 再接続と結果のまとめ |
| `cz/progress.py`, `cz/report.py` | 進捗と一覧の表示 |
| `cz/device.py` | 本体と通信の状態の確認 |
| `cz/ssh.py` | SSH 接続と再接続 |
| `cz/scripts.py`, `cz/snippets.py` | 実機で実行するスクリプト |
| `cz/static/` | 画面(HTML・CSS、役割ごとに分けた `js/`)とパスワード受け渡し用スクリプト |
| `docs/` | 画像と、ドキュメント生成スクリプト |
| `DEVICE_SETUP.ja.md` | 本体の設定を恒久化する手順(任意) |

## 開発

ドキュメント以外のコード(Python、JavaScript、HTML、CSS、シェル)は、コメントも含めて英語で書きます。Python は docstring、JavaScript は JSDoc で説明しています。次のコマンドで HTML にできます(出力は `docs/api/`)。

```bash
python3 docs/build.py
```

```bash
npx jsdoc -r cz/static/js -d docs/api/js
```

2つ目は Node.js が必要で、初回に JSDoc をダウンロードします。

## コントリビューション

コントリビューションは大歓迎です。不具合の報告、提案、プルリクエストをお待ちしています。Linux や WSL で試した結果もぜひ教えてください。コードを変えるときは、docstring と JSDoc、日本語と英語の README もあわせて更新してください。

## 作者

halka

## ライセンス

[MIT License](LICENSE)
