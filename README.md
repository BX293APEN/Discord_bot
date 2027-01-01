# Gemini Discord Bot

Discordのお勉強のため用です。
資金が底をつくてきた！！！！悲しみ！！！！

Discord で `:` から始まるメッセージを送ると、Gemini が返信する Bot です。
以下の手順は Linux(Ubuntu / Debian / Raspberry Pi OS)向けです。

ログインユーザー名に左右されないように、`/Programs` に置き、専用ユーザー `discordbot` で動かします。

## 構成

| パス(`/Programs/Discord_bot/` 以下) | 内容 |
|---|---|
| `src/main.py` | 起動スクリプト |
| `src/config/config.json` | Bot の設定 |
| `src/config/discord2.token` | Discord Bot のトークン(自分で作成) |
| `src/discord_bot/bot_client.py` | Discord の処理 |
| `src/discord_bot/MessageControl/ChatGemini.py` | Gemini の呼び出し |
| `src/discord_bot/MessageControl/GoogleTokenController.py` | Google の認証 |
| `src/config/credentials.json` | OAuth クライアント情報(自分で用意) |
| `src/config/token_gemini.json` | Google のトークン(認証すると作成される) |
| `venv/` | 仮想環境(自分で作成) |

## 1. 事前準備

### Discord

1. [Discord Developer Portal](https://discord.com/developers/applications) で Bot を作り、トークンを取得する
2. **Bot > Privileged Gateway Intents** の 3 項目をすべて有効にする(コードが `Intents.all()` を使うため)
3. Bot をサーバに招待する(メッセージの閲覧・送信とリアクションの追加を許可する)

### Google Cloud

1. **Generative Language API** を有効にする
2. OAuth 同意画面を設定し、自分をテストユーザーに追加する
3. 「デスクトップアプリ」の OAuth クライアントを作り、JSON をダウンロードする
4. ファイル名を `credentials.json` にする(置き場所は `src/config/`。手順 5)

公開ステータスが「テスト」のままだと、約 7 日でトークンが失効します。常時稼働させる場合は「本番環境」にしてください。

## 2. 取得と venv の作成

```bash
sudo apt update
sudo apt install git python3 python3-venv

# 専用ユーザーを作成
sudo useradd --system --no-create-home --shell /usr/sbin/nologin discordbot

sudo mkdir -p /Programs
cd /Programs
sudo git clone https://github.com/BX293APEN/Discord_bot
sudo chown -R discordbot:discordbot /Programs/Discord_bot

cd /Programs/Discord_bot
sudo -u discordbot python3 -m venv venv
```

Python は 3.10 以上を推奨します。

## 3. パッケージのインストール

```bash
cd /Programs/Discord_bot
sudo -u discordbot ./venv/bin/pip install --no-cache-dir discord.py google-auth google-auth-oauthlib requests
```

| パッケージ | 用途 |
|---|---|
| `discord.py` | Discord Bot |
| `google-auth` | Google の認証と、認証付きの通信 |
| `google-auth-oauthlib` | ブラウザでの OAuth 認証 |
| `requests` | HTTP 通信 |

## 4. シェバンの変更

`main.py` の 1 行目に venv の Python を追加し、実行権限を付けます。

```bash
cd /Programs/Discord_bot/src
sudo -u discordbot sed -i '1i #!/Programs/Discord_bot/venv/bin/python3' main.py
sudo -u discordbot chmod +x main.py
head -n 1 main.py
```

`sed` のコマンドは 1 回だけ実行してください(実行するたびに行が増えます)。改行コードは、リポジトリの `.gitattributes` で `*.py` を LF にしています。

## 5. 設定と初回認証

Discord のトークンを 1 行目に書いて保存し、`credentials.json` を配置します。どちらも `src/config/` に置きます。

```bash
cd /Programs/Discord_bot/src
sudo nano config/discord2.token
sudo cp <ダウンロードしたJSONのパス> config/credentials.json

sudo chown discordbot:discordbot config/discord2.token config/credentials.json
sudo chmod 600 config/discord2.token config/credentials.json
```

`config/config.json` の項目は次のとおりです。

| キー | 内容 |
|---|---|
| `adminID` | 起動通知を送る先の ID(省略可) |
| `autoAllowChannel` | 定期処理の送信先(省略可) |

次に、**systemd に登録する前に**一度だけ手動で認証します。トークンを `src/config/` に保存するため、`tokenDir` を指定して実行します。

```bash
cd /Programs/Discord_bot/src
sudo -u discordbot ../venv/bin/python3 -c 'from discord_bot.MessageControl.ChatGemini import ChatGemini; g = ChatGemini(model="gemini-3.5-flash-lite", tokenDir="config"); print(g.ask("日本の首都は？"))'
```

表示された URL を、**同じマシンの**ブラウザで開いて許可します。回答が表示されれば成功で、`config/token_gemini.json` が作成されます。

`ChatGemini.py` を直接実行すると `MessageControl/` の認証ファイルを使うため、Bot の認証には上のコマンドを使ってください。

### 画面の無いサーバの場合

ブラウザのある PC で認証し(`src` で `tokenDir="config"` を指定して同じ Python コードを実行)、できた `token_gemini.json` をサーバにコピーします。

```bash
sudo cp <コピーしてきたtoken_gemini.json> /Programs/Discord_bot/src/config/
sudo chown discordbot:discordbot /Programs/Discord_bot/src/config/token_gemini.json
sudo chmod 600 /Programs/Discord_bot/src/config/token_gemini.json
```

最後に、手動で Bot が動くことを確認します。`Ctrl+C` で終了してから次に進んでください。

```bash
cd /Programs/Discord_bot/src
sudo -u discordbot ./main.py
```

## 6. systemd への登録

```bash
sudo nano /etc/systemd/system/gemini-bot.service
```

```ini
[Unit]
Description=Gemini Discord Bot
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=discordbot
WorkingDirectory=/Programs/Discord_bot/src
ExecStart=/Programs/Discord_bot/src/main.py
Environment=PYTHONUNBUFFERED=1
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

| 設定 | 理由 |
|---|---|
| `User` | フォルダの持ち主である専用ユーザーで動かす |
| `WorkingDirectory` | 作業フォルダ(`main.py` は自分の場所を基準にファイルを読む) |
| `ExecStart` | シェバンにより venv の Python で実行される(`activate` は不要) |

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gemini-bot
systemctl status gemini-bot
journalctl -u gemini-bot -f
```

コードや設定を変えたら `sudo systemctl restart gemini-bot` で反映します。

## 使い方

`:` で始まるメッセージを送ると、❤️ のリアクションを付けてから返信します。

```
:日本の首都は？
```

| 設定(`bot_client.py` の `__init__`) | 現在の値 |
|---|---|
| `model` | `gemini-3.5-flash-lite` |
| `option_gemini` | `{"thinking_level": "medium"}` |
| `system_prompt` | ダウナー系の女の子「ユウ」として短く答える |

`ChatGemini` は起動時に 1 回だけ作成し、会話履歴を引き継ぎます。

| 項目 | 動作 |
|---|---|
| 履歴の範囲 | すべてのチャンネル・ユーザー・DM で共通 |
| `:/reset` | 全員分の履歴をリセット |
| Bot の再起動 | 履歴は引き継がれない |

## 更新

`main.py` はシェバンを追加して変更しているので、いったん元に戻してから取得します。

```bash
cd /Programs/Discord_bot
sudo -u discordbot git checkout -- src/main.py
sudo -u discordbot git pull
sudo -u discordbot sed -i '1i #!/Programs/Discord_bot/venv/bin/python3' src/main.py
sudo -u discordbot chmod +x src/main.py
sudo systemctl restart gemini-bot
```

## トラブルシューティング

| 症状 | 確認すること |
|---|---|
| `203/EXEC` | シェバンのパス、改行コード、実行権限 |
| `ModuleNotFoundError` | シェバンが venv を指しているか、venv にインストールしたか |
| `FileNotFoundError` | `src/config/` のファイル名と配置場所 |
| 起動したまま反応が無い | ネットワーク(`8.8.8.8:53` に接続できるまで待つ) |
| `PrivilegedIntentsRequired` | Developer Portal の Intents |
| `credentials.json` の手順が表示される、`EOFError` | 認証ファイルが無いか失効している。手順 5 をやり直す |
| `API エラー 403` | API の有効化、テストユーザー |

## 注意

`*.token` と `config.json` 以外の JSON は秘密情報を含むため、公開しないでください(現在の `.gitignore` で除外されています)。サーバから Git に登録する場合は、`.gitignore` に `venv/` を追加してください。
