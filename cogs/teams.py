import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional

from database.db import get_session
from database.models import Player, Team
from config import SUPPORTED_GAMES


class Teams(commands.Cog):
    """Sistema de gestión de equipos/clanes"""
    
    def __init__(self, bot):
        self.bot = bot
    
    @app_commands.command(name="crear_equipo", description="Crea un nuevo equipo")
    @app_commands.describe(
        nombre="Nombre del equipo",
        tag="Tag del equipo (3-5 caracteres)",
        juego="Juego principal del equipo",
        descripcion="Descripción del equipo"
    )
    @app_commands.choices(juego=[
        app_commands.Choice(name=game, value=game) for game in SUPPORTED_GAMES
    ])
    async def create_team(
        self,
        interaction: discord.Interaction,
        nombre: str,
        tag: str,
        juego: str,
        descripcion: Optional[str] = None
    ):
        """Crea un nuevo equipo"""
        # Validar tag
        if len(tag) < 2 or len(tag) > 5:
            await interaction.response.send_message(
                "❌ El tag debe tener entre 2 y 5 caracteres",
                ephemeral=True
            )
            return
        
        with get_session() as session:
            # Verificar que el jugador está registrado
            player = session.query(Player).filter_by(
                discord_id=str(interaction.user.id)
            ).first()
            
            if not player:
                await interaction.response.send_message(
                    "❌ Primero debes registrarte con `/registrar`",
                    ephemeral=True
                )
                return
            
            # Verificar nombre y tag únicos
            existing = session.query(Team).filter(
                (Team.name == nombre) | (Team.tag == tag.upper())
            ).first()
            
            if existing:
                await interaction.response.send_message(
                    "❌ Ya existe un equipo con ese nombre o tag",
                    ephemeral=True
                )
                return
            
            # Crear equipo
            new_team = Team(
                name=nombre,
                tag=tag.upper(),
                game=juego,
                leader_id=str(interaction.user.id),
                description=descripcion or f"Equipo de {juego}"
            )
            new_team.members.append(player)
            session.add(new_team)
        
        embed = discord.Embed(
            title=f"🏆 Equipo Creado: [{tag.upper()}] {nombre}",
            description=descripcion or f"Equipo de {juego}",
            color=discord.Color.gold()
        )
        embed.add_field(name="🎮 Juego", value=juego, inline=True)
        embed.add_field(name="👑 Líder", value=interaction.user.mention, inline=True)
        embed.add_field(name="👥 Miembros", value="1/10", inline=True)
        embed.set_footer(text=f"Usa /unirse_equipo {tag.upper()} para unirte")
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="unirse_equipo", description="Únete a un equipo existente")
    @app_commands.describe(tag="Tag del equipo al que quieres unirte")
    async def join_team(self, interaction: discord.Interaction, tag: str):
        """Permite unirse a un equipo"""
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
            
            team = session.query(Team).filter_by(tag=tag.upper()).first()
            
            if not team:
                await interaction.response.send_message(
                    f"❌ No existe ningún equipo con el tag [{tag.upper()}]",
                    ephemeral=True
                )
                return
            
            if player in team.members:
                await interaction.response.send_message(
                    "❌ Ya eres miembro de este equipo",
                    ephemeral=True
                )
                return
            
            if len(team.members) >= team.max_members:
                await interaction.response.send_message(
                    "❌ Este equipo está lleno",
                    ephemeral=True
                )
                return
            
            team.members.append(player)
        
        embed = discord.Embed(
            title="✅ ¡Te has unido al equipo!",
            description=f"Ahora eres parte de **[{team.tag}] {team.name}**",
            color=discord.Color.green()
        )
        embed.add_field(name="🎮 Juego", value=team.game, inline=True)
        embed.add_field(name="👥 Miembros", value=f"{len(team.members)}/{team.max_members}", inline=True)
        
        await interaction.response.send_message(embed=embed)
        
        # Notificar al líder
        leader = self.bot.get_user(int(team.leader_id))
        if leader:
            await leader.send(
                f"👋 **{interaction.user.display_name}** se ha unido a tu equipo [{team.tag}] {team.name}"
            )
    
    @app_commands.command(name="mi_equipo", description="Muestra información de tu equipo")
    async def my_team(self, interaction: discord.Interaction):
        """Muestra los equipos del usuario"""
        with get_session() as session:
            player = session.query(Player).filter_by(
                discord_id=str(interaction.user.id)
            ).first()
            
            if not player or not player.teams:
                await interaction.response.send_message(
                    "❌ No perteneces a ningún equipo. Usa `/crear_equipo` o `/unirse_equipo`",
                    ephemeral=True
                )
                return
            
            embeds = []
            for team in player.teams:
                is_leader = team.leader_id == str(interaction.user.id)
                
                embed = discord.Embed(
                    title=f"[{team.tag}] {team.name}",
                    description=team.description,
                    color=discord.Color.gold() if is_leader else discord.Color.blue()
                )
                
                # Lista de miembros
                member_list = []
                for member in team.members:
                    prefix = "👑 " if member.discord_id == team.leader_id else "• "
                    member_list.append(f"{prefix}{member.username}")
                
                embed.add_field(name="🎮 Juego", value=team.game, inline=True)
                embed.add_field(
                    name="👥 Miembros",
                    value=f"{len(team.members)}/{team.max_members}",
                    inline=True
                )
                embed.add_field(
                    name="📋 Roster",
                    value="\n".join(member_list[:10]),
                    inline=False
                )
                
                if is_leader:
                    embed.set_footer(text="👑 Eres el líder de este equipo")
                
                embeds.append(embed)
            
            await interaction.response.send_message(embeds=embeds)
    
    @app_commands.command(name="equipos", description="Lista todos los equipos del servidor")
    @app_commands.describe(juego="Filtrar por juego")
    async def list_teams(
        self,
        interaction: discord.Interaction,
        juego: Optional[str] = None
    ):
        """Lista todos los equipos disponibles"""
        with get_session() as session:
            query = session.query(Team)
            
            if juego:
                query = query.filter(Team.game == juego)
            
            teams = query.order_by(Team.created_at.desc()).limit(15).all()
            
            if not teams:
                await interaction.response.send_message(
                    "😕 No hay equipos registrados",
                    ephemeral=True
                )
                return
            
            embed = discord.Embed(
                title="🏆 Equipos del Servidor",
                color=discord.Color.purple()
            )
            
            for team in teams:
                embed.add_field(
                    name=f"[{team.tag}] {team.name}",
                    value=f"🎮 {team.game}\n👥 {len(team.members)}/{team.max_members} miembros",
                    inline=True
                )
            
            embed.set_footer(text="Usa /unirse_equipo [TAG] para unirte")
            await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Teams(bot))
