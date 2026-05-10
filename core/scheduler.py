import logging
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    SCHEDULER_AVAILABLE = True
except ImportError:
    SCHEDULER_AVAILABLE = False

# Maps Portuguese day abbreviations to APScheduler day_of_week strings
DAY_MAP = {
    "todos": "mon,tue,wed,thu,fri,sat,sun",
    "seg": "mon",
    "ter": "tue",
    "qua": "wed",
    "qui": "thu",
    "sex": "fri",
    "sab": "sat",
    "dom": "sun",
}


class LiveScheduler:
    def __init__(self):
        if SCHEDULER_AVAILABLE:
            self.scheduler = BackgroundScheduler(timezone="America/Sao_Paulo")
        else:
            self.scheduler = None
        self.jobs: Dict[str, list] = {}
        self.active_live_id: Optional[str] = None
        self.on_live_change: Optional[Callable] = None

    def start(self):
        if self.scheduler and not self.scheduler.running:
            try:
                self.scheduler.start()
                logger.info("Scheduler started")
            except Exception as e:
                logger.error(f"Scheduler start error: {e}")

    def stop(self):
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    def schedule_live(
        self,
        live_id: str,
        start_time: str,
        end_time: str,
        start_callback: Callable,
        end_callback: Callable,
        days: str = "todos",
    ):
        if not self.scheduler:
            logger.warning("Scheduler not available")
            return

        self.remove_live(live_id)

        start_h, start_m = map(int, start_time.split(":"))
        end_h, end_m = map(int, end_time.split(":"))
        day_of_week = DAY_MAP.get(days, "mon,tue,wed,thu,fri,sat,sun")

        start_job = self.scheduler.add_job(
            start_callback,
            CronTrigger(hour=start_h, minute=start_m, day_of_week=day_of_week),
            id=f"{live_id}_start",
            replace_existing=True,
        )
        end_job = self.scheduler.add_job(
            end_callback,
            CronTrigger(hour=end_h, minute=end_m, day_of_week=day_of_week),
            id=f"{live_id}_end",
            replace_existing=True,
        )
        self.jobs[live_id] = [start_job, end_job]
        logger.info(f"Scheduled live '{live_id}' — {start_time} to {end_time} ({days})")

    def remove_live(self, live_id: str):
        if live_id in self.jobs:
            for job in self.jobs[live_id]:
                try:
                    job.remove()
                except Exception:
                    pass
            del self.jobs[live_id]

    def clear_all(self):
        if self.scheduler:
            self.scheduler.remove_all_jobs()
        self.jobs.clear()

    def get_current_live(self, lives: List[dict]) -> Optional[dict]:
        now = datetime.now()
        for live in lives:
            if not live.get("enabled", True):
                continue
            try:
                sh, sm = map(int, live["start_time"].split(":"))
                eh, em = map(int, live["end_time"].split(":"))
                start = now.replace(hour=sh, minute=sm, second=0, microsecond=0)
                end = now.replace(hour=eh, minute=em, second=0, microsecond=0)
                if start <= now <= end:
                    return live
            except Exception:
                pass
        return None

    def get_next_live(self, lives: List[dict]) -> Optional[dict]:
        now = datetime.now()
        upcoming = []
        for live in lives:
            if not live.get("enabled", True):
                continue
            try:
                h, m = map(int, live["start_time"].split(":"))
                live_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
                if live_dt <= now:
                    live_dt += timedelta(days=1)
                upcoming.append((live_dt, live))
            except Exception:
                pass
        if not upcoming:
            return None
        upcoming.sort(key=lambda x: x[0])
        return upcoming[0][1]

    def seconds_until_next(self, lives: List[dict]) -> Optional[int]:
        next_live = self.get_next_live(lives)
        if not next_live:
            return None
        now = datetime.now()
        h, m = map(int, next_live["start_time"].split(":"))
        next_dt = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if next_dt <= now:
            next_dt += timedelta(days=1)
        return int((next_dt - now).total_seconds())
