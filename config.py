import os
from dotenv import load_dotenv

load_dotenv()

# Configuración del bot
BOT_TOKEN = os.getenv("DISCORD_TOKEN")
BOT_PREFIX = "!"
DATABASE_URL = "sqlite:///gaming_bot.db"
print(BOT_TOKEN)
# Juegos soportados
SUPPORTED_GAMES = [
    "Valorant",
    "League of Legends",
    "CS2",
    "Fortnite",
    "Apex Legends",
    "Minecraft",
    "Overwatch 2"
]

# Rangos por juego
GAME_RANKS = {
    "Valorant": ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ascendant", "Immortal", "Radiant"],
    "League of Legends": ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Emerald", "Diamond", "Master", "Grandmaster", "Challenger"],
    "CS2": ["Silver", "Gold Nova", "Master Guardian", "Legendary Eagle", "Supreme", "Global Elite"],
    "Fortnite" : ["Iron", "Bronze", "Silver", "Gold", "Platinum", "Emerald", "Diamond", "Master", "Grandmaster", "Challenger"],
}
