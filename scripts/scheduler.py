from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime
from scripts.main import run_etl
import os

LOG_DIR = "logs/"
LOG_FILE = f"{LOG_DIR}/status.log"

os.makedirs(LOG_DIR, exist_ok=True)

scheduler = BlockingScheduler()

def runner_and_logging():
    try:
        run_etl()
        with open(LOG_FILE, "a") as f:
            f.write(f"{datetime.now()} | SUCCESS | ETL completed\n")

    except Exception as e:
        with open(LOG_FILE, "a") as f:
            f.write(f"{datetime.now()} | FAIL | {str(e)}\n")

scheduler.add_job(runner_and_logging, "cron", minute=0)
print("Scheduler started...")
scheduler.start()
