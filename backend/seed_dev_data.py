from __future__ import annotations

from datetime import datetime, timedelta, timezone
import random

from storage import get_session_maker, init_db
from models import Artist, Album, Track, User, Listen


def main():
    SessionLocal = get_session_maker()
    init_db(SessionLocal)
    s = SessionLocal()
    try:
        # Ensure one user
        user = s.query(User).filter_by(spotify_id='dev_user').one_or_none()
        if not user:
            user = User(spotify_id='dev_user', display_name='Dev User')
            s.add(user)
            s.flush()

        # Ensure one artist/album/track with stable spotify ids
        artist = s.query(Artist).filter_by(spotify_id='artist_dev_testers').one_or_none()
        if not artist:
            artist = Artist(spotify_id='artist_dev_testers', name='The Testers')
            s.add(artist)
            s.flush()
        elif not artist.spotify_id:
            artist.spotify_id = 'artist_dev_testers'

        album = s.query(Album).filter_by(spotify_id='album_dev_hello_world').one_or_none()
        if not album:
            album = Album(spotify_id='album_dev_hello_world', name='Hello World')
            s.add(album)
            s.flush()
        elif not album.spotify_id:
            album.spotify_id = 'album_dev_hello_world'

        tracks = []
        for i in range(1, 6):
            sid = f'track{i:02d}'
            t = s.query(Track).filter_by(spotify_id=sid).one_or_none()
            if not t:
                t = Track(
                    spotify_id=sid,
                    name=f'Test Song {i}',
                    artist_id=artist.id,
                    album_id=album.id,
                    duration_ms=180000,
                    isrc=None,
                )
                s.add(t)
                s.flush()
            tracks.append(t)

        listens_exist = s.query(Listen.id).first() is not None

        if not listens_exist:
            now = datetime.now(timezone.utc)
            for d in range(7):
                day = now - timedelta(days=d)
                for h in range(0, 24, 3):
                    played = day.replace(hour=h, minute=0, second=0, microsecond=0)
                    t = random.choice(tracks)
                    s.add(
                        Listen(
                            user_id=user.id,
                            track_spotify_id=t.spotify_id,
                            played_at_utc=played,
                            ms_played=random.choice([60000, 120000, 180000]),
                            source='recent',
                            device_type='computer',
                            context_type=None,
                            context_id=None,
                            progress_ms_at_log=None,
                        )
                    )
            s.commit()
            print('Seeded dev data.')
        else:
            s.commit()
            print('Dev data already present; skipping listen seeding.')
    finally:
        s.close()


if __name__ == '__main__':
    main()
