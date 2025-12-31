import logging
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.interval import IntervalTrigger
except Exception:
    BackgroundScheduler = None
    IntervalTrigger = None
from scraper.db_init import init_db,get_db_session
from scraper.jumia_scraper import JumiaScraper
from config.settings import LOG_FILE

logger=logging.getLogger("scheduler")

class JumiaScheduler:
    def __init__(self):
        if BackgroundScheduler is None:
            logger.warning("apscheduler not installed — scheduler disabled")
            self.scheduler = None
        else:
            self.scheduler = BackgroundScheduler()
        self.engine=None
        self.is_running=False

    def start_scheduler(self):
        if self.is_running:
            logger.warning("Scheduler already running")
            return
        if self.scheduler is None:
            logger.warning("Scheduler unavailable because apscheduler is not installed")
            return

        self.engine=init_db()
        self.scheduler.add_job(self._scrape_job,trigger=IntervalTrigger(hours=6),id="jumia_scraper",name="Jumia Scraper Job",replace_existing=True)
        self.scheduler.start()
        self.is_running=True
        logger.info("Scheduler started (interval=6h)")

    def _scrape_job(self):
        logger.info("===== SCHEDULED SCRAPE JOB STARTED =====")
        try:
            db=get_db_session(self.engine)
            scraper=JumiaScraper()
            from config.settings import PAGES_TO_SCRAPE
            total=scraper.scrape(num_pages=PAGES_TO_SCRAPE,db=db)
            logger.info(f"Scheduled scrape completed: {total} products")
            db.close()
        except Exception as e:
            logger.error(f"Scheduled scrape failed: {e}")

    def stop_scheduler(self):
        if self.is_running:
            self.scheduler.shutdown()
            self.is_running=False
            logger.info("Scheduler stopped")

    def trigger_scrape_now(self):
        logger.info("===== MANUAL SCRAPE TRIGGERED =====")
        try:
            db=get_db_session(self.engine)
            scraper=JumiaScraper()
            from config.settings import PAGES_TO_SCRAPE
            total=scraper.scrape(num_pages=PAGES_TO_SCRAPE,db=db)
            logger.info(f"Manual scrape completed: {total} products")
            db.close()
            return {"status":"success","products_saved":total}
        except Exception as e:
            logger.error(f"Manual scrape failed: {e}")
            return {"status":"error","message":str(e)}
