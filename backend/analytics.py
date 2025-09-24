from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import Listen, Track, Artist


def _since_for(period: str) -> Optional[datetime]:
    period = (period or '').lower()
    now = datetime.now(timezone.utc)
    if period in ('week', '7d'):
        return now - timedelta(days=7)
    if period in ('month', '30d'):
        return now - timedelta(days=30)
    if period in ('year', '365d'):
        return now - timedelta(days=365)
    return None


def api_overview(db: Session, user_id: int, period: str) -> Dict[str, Any]:
    since = _since_for(period)

    q_plays = db.query(func.count('*')).select_from(Listen).filter(Listen.user_id == user_id)
    if since:
        q_plays = q_plays.filter(Listen.played_at_utc >= since)
    total_plays = int(q_plays.scalar() or 0)

    # Minutes listened from ms_played if available
    q_ms = db.query(func.coalesce(func.sum(Listen.ms_played), 0)).filter(Listen.user_id == user_id)
    if since:
        q_ms = q_ms.filter(Listen.played_at_utc >= since)
    minutes = int((q_ms.scalar() or 0) // 60000)

    return {
        'period': period,
        'total_plays': total_plays,
        'minutes': minutes,
    }


def api_top(db: Session, user_id: int, scope: str, period: str, limit: int) -> Dict[str, Any]:
    since = _since_for(period)
    limit = max(1, min(int(limit or 10), 100))

    if (scope or '').lower() == 'artists':
        q = (
            db.query(Artist.name, func.count('*').label('c'))
            .join(Track, Track.artist_id == Artist.id)
            .join(Listen, Listen.track_spotify_id == Track.spotify_id)
            .filter(Listen.user_id == user_id)
        )
        if since:
            q = q.filter(Listen.played_at_utc >= since)
        rows = (
            q.group_by(Artist.id)
            .order_by(func.count('*').desc())
            .limit(limit)
            .all()
        )
        return {'scope': 'artists', 'items': [{'name': n, 'count': int(c)} for n, c in rows]}

    if (scope or '').lower() == 'tracks':
        q = (
            db.query(Track.name, Artist.name, func.count('*').label('c'))
            .join(Artist, Artist.id == Track.artist_id)
            .join(Listen, Listen.track_spotify_id == Track.spotify_id)
            .filter(Listen.user_id == user_id)
        )
        if since:
            q = q.filter(Listen.played_at_utc >= since)
        rows = (
            q.group_by(Track.id)
            .order_by(func.count('*').desc())
            .limit(limit)
            .all()
        )
        return {
            'scope': 'tracks',
            'items': [{'track': tn, 'artist': an, 'count': int(c)} for tn, an, c in rows],
        }

    return {'scope': scope, 'items': []}


def api_heatmap(db: Session, user_id: int, period: str, artist_id: Optional[int]) -> Dict[str, Any]:
    since = _since_for(period)
    grid = [[0 for _ in range(24)] for _ in range(7)]

    q = db.query(Listen.played_at_utc).filter(Listen.user_id == user_id)
    if artist_id is not None:
        q = (
            db.query(Listen.played_at_utc)
            .join(Track, Track.spotify_id == Listen.track_spotify_id)
            .filter(Listen.user_id == user_id, Track.artist_id == artist_id)
        )
    if since:
        q = q.filter(Listen.played_at_utc >= since)

    for (ts,) in q.all():
        # Ensure tz-aware
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        wd = ts.weekday()  # 0=Mon ... 6=Sun
        hr = ts.hour
        grid[wd][hr] += 1

    return {'period': period, 'z': grid}
