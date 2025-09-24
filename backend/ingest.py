from __future__ import annotations

import os
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Tuple

import requests
from urllib.parse import quote
from dotenv import load_dotenv

from sqlalchemy.orm import Session

from models import User, Artist, Album, Track, Listen


log = logging.getLogger('ingest')
load_dotenv()


# ---------------- OAuth helpers ----------------

def spotify_oauth():
    """Return a tiny object exposing get_authorize_url for login redirect.
    We keep it simple to avoid pulling a heavy SDK here.
    """

    class _OAuth:
        def get_authorize_url(self, state: str) -> str:
            client_id = os.getenv('SPOTIFY_CLIENT_ID', '')
            redirect_uri = os.getenv('SPOTIFY_REDIRECT_URI', 'http://localhost:8000/auth/callback')
            scope = os.getenv('SPOTIFY_SCOPE', 'user-read-email user-read-recently-played user-read-playback-state')
            return (
                'https://accounts.spotify.com/authorize?'
                f'client_id={client_id}'
                f'&response_type=code'
                f'&redirect_uri={quote(redirect_uri, safe="")}'
                f'&scope={quote(scope, safe="")}'
                f'&state={state}'
            )

    return _OAuth()


def exchange_code_for_tokens(code: str) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Exchange auth code for tokens and fetch profile; return (token_data, profile).
    This is a minimal implementation using Spotify Accounts service.
    """
    client_id = os.getenv('SPOTIFY_CLIENT_ID', '')
    client_secret = os.getenv('SPOTIFY_CLIENT_SECRET', '')
    redirect_uri = os.getenv('SPOTIFY_REDIRECT_URI', 'http://localhost:8000/auth/callback')

    token_res = requests.post(
        'https://accounts.spotify.com/api/token',
        data={
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': redirect_uri,
            'client_id': client_id,
            'client_secret': client_secret,
        },
        timeout=20,
    )
    token_res.raise_for_status()
    token_data = token_res.json()

    access_token = token_data.get('access_token')
    prof = requests.get(
        'https://api.spotify.com/v1/me',
        headers={'Authorization': f'Bearer {access_token}'},
        timeout=20,
    )
    prof.raise_for_status()
    profile = prof.json()
    return token_data, profile


def upsert_user_tokens(session: Session, profile: Dict[str, Any], token_data: Dict[str, Any]) -> User:
    spotify_id = profile.get('id')
    user: User | None = session.query(User).filter(User.spotify_id == spotify_id).one_or_none()
    expires_in = int(token_data.get('expires_in', 3600))
    if user is None:
        user = User(
            spotify_id=spotify_id,
            display_name=profile.get('display_name') or profile.get('id'),
        )
        session.add(user)
    user.access_token = token_data.get('access_token')
    user.refresh_token = token_data.get('refresh_token') or user.refresh_token
    user.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return user


# ---------------- Polling job stubs ----------------

def poll_now_playing(session: Session) -> None:
    # Placeholder: In a full version, call Spotify player API and store Listen rows
    log.debug('poll_now_playing: stub')


def poll_recently_played(session: Session) -> None:
    users = session.query(User).filter(User.access_token.isnot(None)).all()
    if not users:
        log.info('poll_recently_played: no linked users yet')
        return

    for user in users:
        try:
            _refresh_access_token(session, user)
            access_token = user.access_token
            if not access_token:
                continue
            r = requests.get(
                'https://api.spotify.com/v1/me/player/recently-played',
                headers={'Authorization': f'Bearer {access_token}'},
                params={'limit': 50},
                timeout=20,
            )
            if r.status_code == 401:
                # Try refresh once
                _refresh_access_token(session, user, force=True)
                access_token = user.access_token
                r = requests.get(
                    'https://api.spotify.com/v1/me/player/recently-played',
                    headers={'Authorization': f'Bearer {access_token}'},
                    params={'limit': 50},
                    timeout=20,
                )
            r.raise_for_status()
            data = r.json()
            items = data.get('items', [])
            inserted = 0
            for it in items:
                track_payload = it.get('track') or {}
                played_at = it.get('played_at')
                if not track_payload or not played_at:
                    continue
                track = _upsert_track(session, track_payload)
                ts = _parse_spotify_ts(played_at)
                # Avoid duplicates
                exists = (
                    session.query(Listen)
                    .filter(
                        Listen.user_id == user.id,
                        Listen.track_spotify_id == track.spotify_id,
                        Listen.played_at_utc == ts,
                    )
                    .first()
                    is not None
                )
                if exists:
                    continue

                ms_played = it.get('ms_played') or track_payload.get('duration_ms') or 0
                context = it.get('context') or {}
                session.add(
                    Listen(
                        user_id=user.id,
                        track_spotify_id=track.spotify_id,
                        played_at_utc=ts,
                        ms_played=int(ms_played) if ms_played is not None else None,
                        source='recent',
                        device_type=None,
                        context_type=context.get('type'),
                        context_id=context.get('uri'),
                        progress_ms_at_log=None,
                    )
                )
                inserted += 1
            log.info('poll_recently_played: user=%s inserted=%s', user.spotify_id, inserted)
        except Exception:
            log.exception('poll_recently_played failed for user %s', getattr(user, 'spotify_id', '?'))


def sync_playlists(session: Session) -> None:
    # Placeholder: fetch user playlists and upsert
    log.debug('sync_playlists: stub')


# ---------------- Internal helpers ----------------

def _parse_spotify_ts(s: str) -> datetime:
    # Spotify returns ISO like 2025-09-19T00:01:02.345Z
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    return datetime.fromisoformat(s)


def _refresh_access_token(session: Session, user: User, force: bool = False) -> None:
    now = datetime.now(timezone.utc)
    if not force and user.token_expires_at and user.token_expires_at > now + timedelta(seconds=60):
        return
    if not user.refresh_token:
        return
    client_id = os.getenv('SPOTIFY_CLIENT_ID', '')
    client_secret = os.getenv('SPOTIFY_CLIENT_SECRET', '')
    res = requests.post(
        'https://accounts.spotify.com/api/token',
        data={
            'grant_type': 'refresh_token',
            'refresh_token': user.refresh_token,
            'client_id': client_id,
            'client_secret': client_secret,
        },
        timeout=20,
    )
    if res.status_code >= 400:
        log.warning('token refresh failed: %s', res.text)
        return
    tok = res.json()
    user.access_token = tok.get('access_token') or user.access_token
    expires_in = int(tok.get('expires_in', 3600))
    user.token_expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    # Spotify may return a new refresh_token sometimes
    if tok.get('refresh_token'):
        user.refresh_token = tok['refresh_token']


def _upsert_track(session: Session, t: Dict[str, Any]) -> Track:
    spotify_id = t.get('id')
    name = t.get('name') or 'Unknown Track'

    artist_payload = (t.get('artists') or [{}])[0] or {}
    artist_spotify_id = artist_payload.get('id')
    artist_name = artist_payload.get('name') or 'Unknown Artist'

    album_payload = t.get('album') or {}
    album_spotify_id = album_payload.get('id')
    album_name = album_payload.get('name') or 'Unknown Album'

    duration_ms = t.get('duration_ms')

    track = session.query(Track).filter(Track.spotify_id == spotify_id).one_or_none()
    if track:
        if duration_ms and track.duration_ms != duration_ms:
            track.duration_ms = duration_ms
        return track

    artist_query = None
    if artist_spotify_id:
        artist_query = session.query(Artist).filter(Artist.spotify_id == artist_spotify_id).one_or_none()
    if artist_query is None:
        artist_query = session.query(Artist).filter(Artist.name == artist_name).one_or_none()
    artist = artist_query
    if not artist:
        artist = Artist(spotify_id=artist_spotify_id, name=artist_name)
        session.add(artist)
        session.flush()
    elif artist_spotify_id and not artist.spotify_id:
        artist.spotify_id = artist_spotify_id

    album_query = None
    if album_spotify_id:
        album_query = session.query(Album).filter(Album.spotify_id == album_spotify_id).one_or_none()
    if album_query is None:
        album_query = session.query(Album).filter(Album.name == album_name).one_or_none()
    album = album_query
    if not album:
        album = Album(spotify_id=album_spotify_id, name=album_name)
        session.add(album)
        session.flush()
    elif album_spotify_id and not album.spotify_id:
        album.spotify_id = album_spotify_id

    track = Track(
        spotify_id=spotify_id,
        name=name,
        artist_id=artist.id,
        album_id=album.id,
        duration_ms=duration_ms,
        isrc=t.get('external_ids', {}).get('isrc'),
    )
    session.add(track)
    session.flush()
    return track
