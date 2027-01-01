from discord_bot import MyClient
from pathlib import Path

if __name__ == "__main__":
    MyClient(
        Path(__file__).resolve().parent / "config/discord2.token", 
        Path(__file__).resolve().parent / "config/config.json", 
        Path(__file__).resolve().parent
    )