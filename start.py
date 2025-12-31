import sys
import logging
from threading import Thread
from api.main import app
from services.scheduler import JumiaScheduler
import uvicorn

logging.basicConfig(level=logging.INFO)
logger=logging.getLogger("main")

def run_api():
    logger.info("Starting FastAPI server on http://localhost:8000")
    uvicorn.run(app,host="0.0.0.0",port=8000,log_level="info")

def main():
    print("\n"+"="*60)
    print("JUMIA SCRAPER - JOUR 2 (API + SCHEDULER)")
    print("="*60+"\n")

    try:
        scheduler=JumiaScheduler()
        scheduler.start_scheduler()

        print("Starting API server...")
        run_api()

    except KeyboardInterrupt:
        print("\n\nShutting down...")
        scheduler.stop_scheduler()
        sys.exit(0)
    except Exception as e:
        print(f"ERROR: {e}")
        sys.exit(1)

if __name__=="__main__":
    main()
