from discord import (
    Client,
    Intents,
    Activity,
    ActivityType
)
from discord.ext import tasks
from time import sleep
from json import loads
from zoneinfo import ZoneInfo
from datetime import datetime
from pathlib import Path
import socket, asyncio

from .MessageControl.ChatGemini import ChatGemini

class MyClient(Client):
    BASE_DIR = Path(__file__).resolve().parent
    def __init__(
        self, 
        TOKENFILE = "discord.token", 
        configFile = "config.json",
        workspace = None,
        autorun = True, 
    ):
        intents = Intents.all()
        intents.message_content = True
        super().__init__(intents=intents)

        self.workspace = self.BASE_DIR if workspace is None else Path(workspace)

        with open(configFile, "r", encoding="UTF-8") as configFile:
            self.config = loads(configFile.read())
        
        self.weekdayName = ("月","火","水","木","金","土","日")

        while not self.check_network():
            sleep(5)

        with open(TOKENFILE, "r", encoding="UTF-8") as tokenFile:
            self.TOKEN = tokenFile.read().split("\n")[0]
        
        # ## Gemini は起動時に 1 回だけ作成する(会話履歴を保持するため)
        self.gemini = ChatGemini(
            model           ="gemini-3.5-flash-lite",
            system_prompt   = f"""
# 回答形式
マイペースなダウナー系の女の子ぽくフレンドリーに短く答えてください

# 設定
- 名前 : ユウ
- 一人称 : 私
- 性別 : 女
""",
            option_gemini   ={"thinking_level": "medium"},
            tokenDir        = self.workspace / "config",
        )
        self.gemini_lock = asyncio.Lock()   # 履歴が混ざらないよう 1 件ずつ処理する

        if autorun:
            self.run(self.TOKEN)
    
    def check_network(self, host="8.8.8.8", port=53, timeout=1):
        try:
            with socket.socket() as sock:
                sock.settimeout(timeout)
                sock.connect((host, port))
            return True
        except:
            return False
    
    async def send_message(self, text, channelID):
        channel = self.get_channel(channelID)               # サーバチャンネル用
        if channel is None:
            channel = await self.fetch_user(channelID)      # DM用

        if channel is not None:
            await channel.send(text)
    
    def send_discord(self, sendMessage, channelID):         # 別スレッドからの送信操作
        asyncio.run(self.send_message(sendMessage, channelID))

    def __str__(self):
        return f"{self.user.name} : {self.user.id}"
    
    async def on_ready(self): # 起動時に動作する処理
        if "adminID" in self.config:
            await self.send_message(f"ログインしました", self.config["adminID"])
            print(str(self))

        if "autoAllowChannel" in self.config:
            self.schedule.start(self.config["autoAllowChannel"])
        

    @tasks.loop(seconds=60) # 60秒に一回ループ
    async def schedule(self, channelList = [], tz = "Asia/Tokyo"):
        activity        = Activity(name="チャットメッセージ", type=ActivityType.watching)
        await self.change_presence(activity=activity)

        nowTZTime      = datetime.now(ZoneInfo(tz))
        nowTZdate      = f"{str(nowTZTime.month)}/{str(nowTZTime.day)}"
        nowTZWeekday   = self.weekdayName[nowTZTime.weekday()]
        nowTZHour      = nowTZTime.hour
        nowTZMinute    = nowTZTime.minute
        nowTZSecond    = nowTZTime.second
        sendText        = ""
        eventFlag       = 0

        if sendText != "":
            for channel in channelList:
                await self.send_message(sendText, channel["id"])
    
    def ask_gemini(self, text):
        """
        ## Gemini への質問(古い履歴はやり直す)

        | 引数 | 型 | 説明 |
        |---|---|---|
        | `text` | `str` | 質問 |

        | 戻り値の型 | 内容 |
        |---|---|
        | `str` | Gemini の回答 |

        | 例外 | 条件 |
        |---|---|
        | `RuntimeError` | API がエラーを返した |

        | エラー | 履歴がある場合の動作 |
        |---|---|
        | `400` `403` `404` | 履歴が期限切れの可能性があるため、消して 1 回だけ再試行 |
        | その他 | 履歴を残してそのまま送出 |
        """
        try:
            return self.gemini.ask(text)
        except RuntimeError as e:
            expired = str(e).startswith(("API エラー 400", "API エラー 403", "API エラー 404"))
            if self.gemini.last_id is None or not expired:
                raise
            self.gemini.reset()
            return self.gemini.ask(text)

    async def on_message(self, message): # メッセージを受信
        if (
            message.author.bot or                       # メッセージ送信者がBotだった場合は無視する
            not message.content.startswith(":")         # 呼び出しコマンドではない場合は無視する
        ):  
            return
    
        await message.add_reaction("❤️")
        # 同時に届いても返信先が入れ替わらないよう、ローカル変数を使う
        channelID = message.channel.id
        text = message.content.replace(":", "", 1).replace("\n", "")
        try:
            async with self.gemini_lock:
                msg = await asyncio.to_thread(self.ask_gemini, text)    # Bot を止めずに待つ
        except Exception as e:
            print(e)
            msg = "ごめん、うまく答えられなかった…"
        await self.send_message(msg, channelID)
