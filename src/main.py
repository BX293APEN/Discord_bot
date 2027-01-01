from discord_bot import MyClient
from pathlib import Path

if __name__ == "__main__":
    MyClient(
        "config/discord2.token", 
        "config/config.json", 
        Path(__file__).resolve().parent
    )