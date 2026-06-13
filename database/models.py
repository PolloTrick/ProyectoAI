from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, Boolean, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

# Tabla de asociación para miembros de equipo
team_members = Table(
    'team_members',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('players.id')),
    Column('team_id', Integer, ForeignKey('teams.id'))
)

class Player(Base):
    """Modelo para jugadores registrados"""
    __tablename__ = 'players'
    
    id = Column(Integer, primary_key=True)
    discord_id = Column(String(20), unique=True, nullable=False)
    username = Column(String(100), nullable=False)
    favorite_game = Column(String(50))
    rank = Column(String(50))
    region = Column(String(20), default="LATAM")
    looking_for_group = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    teams = relationship("Team", secondary=team_members, back_populates="members")
    stats = relationship("GameStats", back_populates="player")
    
    def __repr__(self):
        return f"<Player {self.username}>"


class Team(Base):
    """Modelo para equipos/clanes"""
    __tablename__ = 'teams'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    tag = Column(String(10), unique=True, nullable=False)
    game = Column(String(50), nullable=False)
    leader_id = Column(String(20), nullable=False)
    description = Column(String(500))
    max_members = Column(Integer, default=10)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    members = relationship("Player", secondary=team_members, back_populates="teams")
    
    def __repr__(self):
        return f"<Team [{self.tag}] {self.name}>"


class GameStats(Base):
    """Modelo para estadísticas de partidas"""
    __tablename__ = 'game_stats'
    
    id = Column(Integer, primary_key=True)
    player_id = Column(Integer, ForeignKey('players.id'), nullable=False)
    game = Column(String(50), nullable=False)
    wins = Column(Integer, default=0)
    losses = Column(Integer, default=0)
    kills = Column(Integer, default=0)
    deaths = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    matches_played = Column(Integer, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    # Relaciones
    player = relationship("Player", back_populates="stats")
    
    @property
    def kda(self):
        """Calcula el KDA del jugador"""
        if self.deaths == 0:
            return (self.kills + self.assists)
        return round((self.kills + self.assists) / self.deaths, 2)
    
    @property
    def win_rate(self):
        """Calcula el porcentaje de victorias"""
        total = self.wins + self.losses
        if total == 0:
            return 0
        return round((self.wins / total) * 100, 1)


class LFGPost(Base):
    """Modelo para publicaciones de búsqueda de grupo"""
    __tablename__ = 'lfg_posts'
    
    id = Column(Integer, primary_key=True)
    player_discord_id = Column(String(20), nullable=False)
    game = Column(String(50), nullable=False)
    message = Column(String(500))
    players_needed = Column(Integer, default=1)
    rank_requirement = Column(String(50))
    expires_at = Column(DateTime)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
