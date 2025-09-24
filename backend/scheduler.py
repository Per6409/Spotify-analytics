import os
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from storage import get_session_maker
from ingest import poll_now_playing, poll_recently_played, sync_playlists


log = logging.getLogger('scheduler')


_scheduler = None


def start_scheduler(SessionLocal):
    global _scheduler
    if _scheduler:
        return _scheduler
    _scheduler = BackgroundScheduler()
    now_iv = int(os.getenv('POLL_NOW_PLAYING_INTERVAL', '20'))
    rec_iv = int(os.getenv('POLL_RECENTLY_PLAYED_INTERVAL', '1800'))
    pl_iv = int(os.getenv('POLL_PLAYLISTS_INTERVAL', '21600'))

    def _job(fn):
        def run():
            s = SessionLocal()
            try:
                fn(s)
                s.commit()
            except Exception:
                log.exception('job failed')
                s.rollback()
            finally:
                s.close()
        return run

    _scheduler.add_job(
        _job(poll_now_playing),
        IntervalTrigger(seconds=now_iv),
        id='now_playing',
        max_instances=1,
        coalesce=True,
    )
    _scheduler.add_job(
        _job(poll_recently_played),
        IntervalTrigger(seconds=rec_iv),
        id='recently_played',
        max_instances=1,
        coalesce=True,
    )
    _scheduler.add_job(
        _job(sync_playlists),
        IntervalTrigger(seconds=pl_iv),
        id='playlists',
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    log.info('scheduler started')
    return _scheduler