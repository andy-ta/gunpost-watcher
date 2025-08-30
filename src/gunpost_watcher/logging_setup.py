import logging
import logging.config
import os
import yaml

def setup_logging():
    cfg_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config", "logging.yaml")
    alt = "/app/config/logging.yaml"
    path = alt if os.path.exists(alt) else cfg_path
    with open(path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    logging.config.dictConfig(config)
