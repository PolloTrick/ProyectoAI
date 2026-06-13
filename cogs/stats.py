import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from datetime import datetime

from database.db import get_session
from database.models import Player, GameStats
from config import SUPPORTED_GAMES


class Stats(commands.Cog):
    """Sistema de estadísticas de partidas"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="registrar_partida", description="Registra el resultado de una partida")
    @app_commands.describe(
        juego="Juego de la partida",
        resultado="¿Ganaste o perdiste?",
        kills="Número de kills",
        deaths="Número de muertes",
        assists="Número de asistencias"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    @app_commands.choices(resultado=[
        app_commands.Choice(name="Victoria", value="win"),
        app_commands.Choice(name="Derrota", value="loss")
    ])
    async def log_match(
        self,
        interaction: discord.Interaction,
        juego: str,
        resultado: str,
        kills: int = 0,
        deaths: int = 0,
        assists: int = 0
    ):
        """Registra una partida y actualiza estadísticas"""
        with get_session() as session:
            player = session.query(Player).filter_by(
                discord_id=str(interaction.user.id)
            ).first()
            
            if not player:
                await interaction.response.send_message(
                    "❌ Primero debes registrarte con `/registrar`",
                    ephemeral=True
                )
                return
            
            # Buscar o crear estadísticas para este juego
            stats = session.query(GameStats).filter_by(
                player_id=player.id,
                game=juego
            ).first()
            
            if not stats:
              stats = GameStats(
        player_id=player.id,
        game=juego,
        matches_played=0,
        wins=0,
        losses=0,
        kills=0,
        deaths=0,
        assists=0
    )
            session.add(stats)
            
            # Actualizar estadísticas
            stats.matches_played = (stats.matches_played or 0) + 1
            stats.kills = (stats.kills or 0) + kills
            stats.deaths = (stats.deaths or 0) + deaths
            stats.assists = (stats.assists or 0) + assists
            stats.last_updated = datetime.utcnow()
            
            if resultado == "win":
                stats.wins = (stats.wins or 0) + 1
                result_text = "🏆 Victoria"
                color = discord.Color.green()
            else:
                stats.losses = (stats.losses or 0) + 1
                result_text = "💀 Derrota"
                color = discord.Color.red()
            
            # Crear embed con resumen
            embed = discord.Embed(
                title=f"📊 Partida Registrada - {juego}",
                color=color
            )
            embed.add_field(name="Resultado", value=result_text, inline=True)
            embed.add_field(name="K/D/A", value=f"{kills}/{deaths}/{assists}", inline=True)
            embed.add_field(name="KDA", value=f"{stats.kda}", inline=True)
            
            embed.add_field(name="📈 Estadísticas Totales", value="─" * 20, inline=False)
            embed.add_field(name="Partidas", value=str(stats.matches_played), inline=True)
            embed.add_field(name="Win Rate", value=f"{stats.win_rate}%", inline=True)
            embed.add_field(name="W/L", value=f"{stats.wins}/{stats.losses}", inline=True)
            
            embed.set_thumbnail(url=interaction.user.display_avatar.url)
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="stats", description="Muestra tus estadísticas o las de otro jugador")
    @app_commands.describe(
        jugador="Jugador del que ver estadísticas (opcional)",
        juego="Filtrar por juego específico"
    )
    async def view_stats(
        self,
        interaction: discord.Interaction,
        jugador: Optional[discord.Member] = None,
        juego: Optional[str] = None
    ):
        """Muestra estadísticas de un jugador"""
        target = jugador or interaction.user
        
        with get_session() as session:
            player = session.query(Player).filter_by(
                discord_id=str(target.id)
            ).first()
            
            if not player:
                await interaction.response.send_message(
                    f"❌ {'Ese jugador no está' if jugador else 'No estás'} registrado",
                    ephemeral=True
                )
                return
            
            query = session.query(GameStats).filter_by(player_id=player.id)
            
            if juego:
                query = query.filter_by(game=juego)
            
            all_stats = query.all()
            
            if not all_stats:
                await interaction.response.send_message(
                    "📊 No hay estadísticas registradas aún",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title=f"📊 Estadísticas de {target.display_name}",
                color=discord.Color.blue()
            )
            embed.set_thumbnail(url=target.display_avatar.url)
            
            # Totales globales
            total_matches = sum(s.matches_played for s in all_stats)
            total_wins = sum(s.wins for s in all_stats)
            total_kills = sum(s.kills for s in all_stats)
            total_deaths = sum(s.deaths for s in all_stats)
            
            global_wr = round((total_wins / total_matches) * 100, 1) if total_matches > 0 else 0
            global_kd = round(total_kills / total_deaths, 2) if total_deaths > 0 else total_kills
            
            embed.add_field(
                name="🌍 Estadísticas Globales",
                value=f"**Partidas:** {total_matches}\n"
                      f"**Win Rate:** {global_wr}%\n"
                      f"**K/D:** {global_kd}",
                inline=False
            )
            
            # Por juego
            for stats in all_stats:
                embed.add_field(
                    name=f"🎮 {stats.game}",
                    value=f"**Partidas:** {stats.matches_played}\n"
                          f"**W/L:** {stats.wins}/{stats.losses} ({stats.win_rate}%)\n"
                          f"**KDA:** {stats.kda}\n"
                          f"**K/D/A:** {stats.kills}/{stats.deaths}/{stats.assists}",
                    inline=True
                )
            
            # Mejor juego
            if len(all_stats) > 1:
                best = max(all_stats, key=lambda s: s.win_rate if s.matches_played >= 5 else 0)
                if best.matches_played >= 5:
                    embed.set_footer(text=f"🏆 Mejor juego: {best.game} ({best.win_rate}% WR)")
            
            await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="leaderboard", description="Muestra el ranking de jugadores")
    @app_commands.describe(
        juego="Juego del ranking",
        criterio="Criterio de ordenación"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    @app_commands.choices(criterio=[
        app_commands.Choice(name="Win Rate", value="winrate"),
        app_commands.Choice(name="KDA", value="kda"),
        app_commands.Choice(name="Partidas Jugadas", value="matches"),
        app_commands.Choice(name="Victorias", value="wins")
    ])
    async def leaderboard(
        self,
        interaction: discord.Interaction,
        juego: str,
        criterio: str = "winrate"
    ):
        """Muestra el ranking de jugadores por juego"""
        with get_session() as session:
            stats_list = session.query(GameStats).filter(
                GameStats.game == juego,
                GameStats.matches_played >= 5  # Mínimo 5 partidas
            ).all()
            
            if not stats_list:
                await interaction.response.send_message(
                    f"📊 No hay suficientes datos para {juego}. Se necesitan al menos 5 partidas.",
                    ephemeral=True
                )
                return
            
            # Ordenar según criterio
            if criterio == "winrate":
                stats_list.sort(key=lambda s: s.win_rate, reverse=True)
                stat_name = "Win Rate"
                get_value = lambda s: f"{s.win_rate}%"
            elif criterio == "kda":
                stats_list.sort(key=lambda s: s.kda, reverse=True)
                stat_name = "KDA"
                get_value = lambda s: str(s.kda)
            elif criterio == "matches":
                stats_list.sort(key=lambda s: s.matches_played, reverse=True)
                stat_name = "Partidas"
                get_value = lambda s: str(s.matches_played)
            else:  # wins
                stats_list.sort(key=lambda s: s.wins, reverse=True)
                stat_name = "Victorias"
                get_value = lambda s: str(s.wins)
            
            # Crear leaderboard
            embed = discord.Embed(
                title=f"🏆 Leaderboard - {juego}",
                description=f"Ranking por **{stat_name}**",
                color=discord.Color.gold()
            )
            
            medals = ["🥇", "🥈", "🥉"]
            leaderboard_text = []
            
            for i, stats in enumerate(stats_list[:10]):
                player = stats.player
                medal = medals[i] if i < 3 else f"`{i+1}.`"
                leaderboard_text.append(
                    f"{medal} **{player.username}** - {get_value(stats)}"
                )
            
            embed.add_field(
                name="Top 10",
                value="\n".join(leaderboard_text) or "Sin datos",
                inline=False
            )
            
            # Posición del usuario
            user_stats = next(
                (s for s in stats_list if s.player.discord_id == str(interaction.user.id)),
                None
            )
            if user_stats:
                user_pos = stats_list.index(user_stats) + 1
                embed.set_footer(text=f"Tu posición: #{user_pos} ({get_value(user_stats)})")
            
            await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Stats(bot))
