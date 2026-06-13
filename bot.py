import discord
from discord.ext import commands
import asyncio
import logging

from config import BOT_TOKEN, BOT_PREFIX
from database.db import init_db

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('GamingBot')


class GamingBot(commands.Bot):
    """Bot principal para servidores de gaming"""
    
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True
        intents.reactions = True
        
        super().__init__(
            command_prefix=BOT_PREFIX,
            intents=intents,
            description="Bot para comunidades de gaming"
        )
    
    async def setup_hook(self):
        """Carga los cogs y sincroniza comandos"""
        # Cargar extensiones
        cogs = [
            'cogs.matchmaking',
            'cogs.teams',
            'cogs.stats'
        ]
        
        for cog in cogs:
            try:
                await self.load_extension(cog)
                logger.info(f"✅ Cargado: {cog}")
            except Exception as e:
                logger.error(f"❌ Error cargando {cog}: {e}")
        
        # Sincronizar comandos slash
        await self.tree.sync()
        logger.info("✅ Comandos slash sincronizados")
    
    async def on_ready(self):
        """Evento cuando el bot está listo"""
        logger.info(f"🎮 {self.user} conectado y listo!")
        logger.info(f"📊 Servidores: {len(self.guilds)}")
        
        # Estado personalizado
        activity = discord.Activity(
            type=discord.ActivityType.playing,
            name="/registrar para comenzar"
        )
        await self.change_presence(activity=activity)
    
    async def on_guild_join(self, guild):
        """Mensaje de bienvenida al unirse a un servidor"""
        # Buscar canal de sistema o general
        channel = guild.system_channel or discord.utils.get(guild.text_channels, name='general')
        
        if channel and channel.permissions_for(guild.me).send_messages:
            embed = discord.Embed(
                title="🎮 ¡Hola! Soy Gaming Bot",
                description="Gracias por invitarme. Estos son mis comandos principales:",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="🔍 Matchmaking",
                value="`/registrar` - Registra tu perfil\n"
                      "`/lfg` - Busca compañeros\n"
                      "`/buscar_jugadores` - Ve quién busca grupo",
                inline=False
            )
            embed.add_field(
                name="🏆 Equipos",
                value="`/crear_equipo` - Crea un equipo\n"
                      "`/unirse_equipo` - Únete a un equipo\n"
                      "`/equipos` - Lista de equipos",
                inline=False
            )
            embed.add_field(
                name="📊 Estadísticas",
                value="`/registrar_partida` - Registra una partida\n"
                      "`/stats` - Ve tus estadísticas\n"
                      "`/leaderboard` - Rankings",
                inline=False
            )
            
            await channel.send(embed=embed)


async def main():
    """Función principal"""
    # Inicializar base de datos
    init_db()
    
    # Crear e iniciar bot
    bot = GamingBot()
    
    async with bot:
        await bot.start(BOT_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
