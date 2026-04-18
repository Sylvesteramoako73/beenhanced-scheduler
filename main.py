import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "lib"))

from scheduler import run_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

if __name__ == "__main__":
    for d in ("temp", "data", "assets"):
        os.makedirs(d, exist_ok=True)
    run_scheduler()
