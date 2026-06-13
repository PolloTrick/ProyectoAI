import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime, timedelta
from typing import Optional
import asyncio

from database.db import get_session
from database.models import Player, LFGPost
from config import SUPPORTED_GAMES, GAME_RANKS


class Matchmaking(commands.Cog):
    """Sistema de búsqueda de compañeros de juego"""
    
    def __init__(self, bot):
        self.bot = bot
        self.active_searches = {}  # Cache de búsquedas activas
    
    @app_commands.command(name="registrar", description="Registra tu perfil de jugador")
    @app_commands.describe(
        juego="Tu juego principal",
        rango="Tu rango actual en el juego",
        region="Tu región de juego"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    @app_commands.choices(region=[
        app_commands.Choice(name="LATAM", value="LATAM"),
        app_commands.Choice(name="NA", value="NA"),
        app_commands.Choice(name="EU", value="EU"),
        app_commands.Choice(name="ASIA", value="ASIA")
    ])
    async def register(
        self,
        interaction: discord.Interaction,
        juego: str,
        rango: str,
        region: str = "LATAM"
    ):
        """Registra un nuevo jugador en el sistema"""
        with get_session() as session:
            # Verificar si ya existe
            existing = session.query(Player).filter_by(
                discord_id=str(interaction.user.id)
            ).first()
            
            if existing:
                # Actualizar perfil existente
                existing.favorite_game = juego
                existing.rank = rango
                existing.region = region
                existing.username = interaction.user.display_name
                
                embed = discord.Embed(
                    title="✅ Perfil Actualizado",
                    color=discord.Color.green()
                )
            else:
                # Crear nuevo jugador
                new_player = Player(
                    discord_id=str(interaction.user.id),
                    username=interaction.user.display_name,
                    favorite_game=juego,
                    rank=rango,
                    region=region
                )
                session.add(new_player)
                
                embed = discord.Embed(
                    title="🎮 ¡Registro Exitoso!",
                    description="Tu perfil de jugador ha sido creado",
                    color=discord.Color.blue()
                )
            
            embed.add_field(name="Juego", value=juego, inline=True)
            embed.add_field(name="Rango", value=rango, inline=True)
            embed.add_field(name="Región", value=region, inline=True)
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="lfg", description="Publica que estás buscando grupo")
    @app_commands.describe(
        juego="Juego para el que buscas grupo",
        jugadores="Cantidad de jugadores que necesitas",
        mensaje="Mensaje adicional para tu búsqueda",
        rango_minimo="Rango mínimo requerido (opcional)"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    async def looking_for_group(
        self,
        interaction: discord.Interaction,
        juego: str,
        jugadores: int = 1,
        mensaje: Optional[str] = None,
        rango_minimo: Optional[str] = None
    ):
        """Publica una búsqueda de grupo"""
        with get_session() as session:
            # Verificar registro del jugador
            player = session.query(Player).filter_by(
                discord_id=str(interaction.user.id)
            ).first()
            
            if not player:
                await interaction.response.send_message(
                    "❌ Primero debes registrarte con `/registrar`",
                    ephemeral=True
                )
                return
            player_region = player.region
            # Desactivar búsquedas anteriores del mismo usuario
            session.query(LFGPost).filter_by(
                player_discord_id=str(interaction.user.id),
                active=True
            ).update({"active": False})
            
            # Crear nueva búsqueda
            lfg_post = LFGPost(
                player_discord_id=str(interaction.user.id),
                game=juego,
                message=mensaje or f"Buscando {jugadores} para {juego}",
                players_needed=jugadores,
                rank_requirement=rango_minimo,
                expires_at=datetime.utcnow() + timedelta(hours=2)
            )
            session.add(lfg_post)
        
        # Crear embed de búsqueda
        embed = discord.Embed(
            title=f"🔍 Buscando Grupo - {juego}",
            description=mensaje or "¡Únete a mi grupo!",
            color=discord.Color.orange(),
            timestamp=datetime.utcnow()
        )
        embed.add_field(name="👤 Jugador", value=interaction.user.mention, inline=True)
        embed.add_field(name="🎮 Juego", value=juego, inline=True)
        embed.add_field(name="👥 Buscando", value=f"{jugadores} jugador(es)", inline=True)
        
        if rango_minimo:
            embed.add_field(name="📊 Rango Mínimo", value=rango_minimo, inline=True)
        
        embed.add_field(name="🌎 Región", value=player_region, inline=True)
        embed.add_field(name="⏰ Expira en", value="2 horas", inline=True)
        embed.set_thumbnail(url=interaction.user.display_avatar.url)
        embed.set_footer(text="Reacciona con ✋ para unirte")
        
        await interaction.response.send_message(embed=embed)
        
        # Obtener el mensaje y agregar reacción
        message = await interaction.original_response()
        await message.add_reaction("✋")
        
        # Almacenar en cache
        self.active_searches[message.id] = {
            "author_id": interaction.user.id,
            "game": juego,
            "needed": jugadores,
            "joined": []
        }
    
    @app_commands.command(name="buscar_jugadores", description="Busca jugadores disponibles")
    @app_commands.describe(
        juego="Filtrar por juego",
        region="Filtrar por región"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    async def search_players(
        self,
        interaction: discord.Interaction,
        juego: Optional[str] = None,
        region: Optional[str] = None
    ):
        """Busca jugadores que estén buscando grupo"""
        with get_session() as session:
            query = session.query(LFGPost).filter(
                LFGPost.active == True,
                LFGPost.expires_at > datetime.utcnow()
            )
            
            if juego:
                query = query.filter(LFGPost.game == juego)
            
            posts = query.order_by(LFGPost.created_at.desc()).limit(10).all()
            
            if not posts:
                await interaction.response.send_message(
                    "😕 No hay jugadores buscando grupo en este momento",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title="🎮 Jugadores Buscando Grupo",
                color=discord.Color.purple()
            )
            
            for post in posts:
                player = session.query(Player).filter_by(
                    discord_id=post.player_discord_id
                ).first()
                
                time_left = post.expires_at - datetime.utcnow()
                minutes_left = int(time_left.total_seconds() / 60)
                
                embed.add_field(
                    name=f"{post.game} - {player.username if player else 'Desconocido'}",
                    value=f"📝 {post.message}\n"
                          f"👥 Necesita: {post.players_needed}\n"
                          f"⏰ Expira en: {minutes_left} min",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
    
    @commands.Cog.listener()
    async def on_reaction_add(self, reaction, user):
        """Maneja las reacciones para unirse a grupos"""
        if user.bot:
            return
        
        if str(reaction.emoji) != "✋":
            return
        
        search = self.active_searches.get(reaction.message.id)
        if not search:
            return
        
        if user.id == search["author_id"]:
            return
        
        if user.id in search["joined"]:
            return
        
        search["joined"].append(user.id)
        
        # Notificar al autor
        author = self.bot.get_user(search["author_id"])
        if author:
            await author.send(
                f"🎮 **{user.display_name}** quiere unirse a tu grupo de {search['game']}!"
            )


async def setup(bot):
    await bot.add_cog(Matchmaking(bot))
