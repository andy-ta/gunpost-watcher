import logging
import logging.config
import os
import yaml

def setup_logging():
    here = os.path.dirname(__file__)            # .../src/gunpost_bot
    repo_root = os.path.abspath(os.path.join(here, "..", ".."))  # go up to project root
    candidates = [
        os.path.join(repo_root, "config", "logging.yaml"),
        "/app/config/logging.yaml",  # inside container
    ]
    for path in candidates:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            logging.config.dictConfig(config)
            return
    # fallback: basic logging
    logging.basicConfig(level=logging.INFO)
