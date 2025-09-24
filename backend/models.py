from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    display_name: Mapped[Optional[str]]
    access_token: Mapped[Optional[str]]
    refresh_token: Mapped[Optional[str]]
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)


class Artist(Base):
    __tablename__ = 'artists'
    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[Optional[str]] = mapped_column(String, unique=True, index=True, nullable=True)
    name: Mapped[str]


class Album(Base):
    __tablename__ = 'albums'
    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[Optional[str]] = mapped_column(String, unique=True, index=True, nullable=True)
    name: Mapped[str]


class Track(Base):
    __tablename__ = 'tracks'
    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str]
    artist_id: Mapped[int] = mapped_column(ForeignKey('artists.id'))
    album_id: Mapped[int] = mapped_column(ForeignKey('albums.id'))
    duration_ms: Mapped[Optional[int]]
    isrc: Mapped[Optional[str]]


class Listen(Base):
    __tablename__ = 'listens'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    track_spotify_id: Mapped[str] = mapped_column(String, index=True)
    played_at_utc: Mapped[datetime] = mapped_column(DateTime)
    ms_played: Mapped[Optional[int]]
    source: Mapped[str]  # now|recent
    device_type: Mapped[Optional[str]]
    context_type: Mapped[Optional[str]]
    context_id: Mapped[Optional[str]]
    progress_ms_at_log: Mapped[Optional[int]]

    __table_args__ = (
        UniqueConstraint('user_id', 'track_spotify_id', 'played_at_utc', name='uq_listen_unique'),
    )


class Playlist(Base):
    __tablename__ = 'playlists'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    spotify_id: Mapped[str] = mapped_column(String, index=True)
    name: Mapped[Optional[str]]
    owner_spotify_id: Mapped[Optional[str]]
    snapshot_id: Mapped[Optional[str]]
    excluded_from_stats: Mapped[Optional[bool]] = mapped_column(Boolean)


class PlaylistTrack(Base):
    __tablename__ = 'playlist_tracks'
    id: Mapped[int] = mapped_column(primary_key=True)
    playlist_id: Mapped[int] = mapped_column(ForeignKey('playlists.id'), index=True)
    track_id: Mapped[int] = mapped_column(ForeignKey('tracks.id'), index=True)
    added_at_utc: Mapped[datetime]


class AggHourly(Base):
    __tablename__ = 'agg_hourly'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    date: Mapped[str]  # YYYY-MM-DD
    hour: Mapped[int]
    plays: Mapped[int]
    minutes: Mapped[int]


class AggDaily(Base):
    __tablename__ = 'agg_daily'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    date: Mapped[str]  # YYYY-MM-DD
    artist_id: Mapped[int] = mapped_column(ForeignKey('artists.id'))
    track_count: Mapped[int]
    minutes_listened: Mapped[int]
    first_listens: Mapped[int]


class SessionSpan(Base):
    __tablename__ = 'sessions'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    start_utc: Mapped[datetime] = mapped_column(DateTime)
    end_utc: Mapped[datetime] = mapped_column(DateTime)
    plays: Mapped[int]
    minutes: Mapped[int]


class EventNote(Base):
    __tablename__ = 'events'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), index=True)
    ts_utc: Mapped[datetime] = mapped_column(DateTime)
    title: Mapped[str]
    note: Mapped[Optional[str]]
