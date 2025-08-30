import os

class Settings:
    def __init__(self):
        self.DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN", "")
        self.GUILD_ID = os.environ.get("GUILD_ID")
        self.CHECK_INTERVAL_SEC = int(os.environ.get("CHECK_INTERVAL_SEC", "300"))
        self.STORE_PATH = os.environ.get("STORE_PATH", "/app/data/gunpost_watches.json")
        self.TZ = os.environ.get("TZ", "UTC")
        if not self.DISCORD_TOKEN:
            raise SystemExit("DISCORD_TOKEN env var is required.")

settings = Settings()
