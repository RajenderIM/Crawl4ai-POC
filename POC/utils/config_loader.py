import json
import os
from typing import List


def load_all_configs(config_dir: str = "configs") -> List[dict]:
    """
    Load all JSON config files from the configs directory.
    """
    configs = []

    for file in sorted(os.listdir(config_dir)):
        if not file.endswith(".json"):
            continue

        path = os.path.join(config_dir, file)

        with open(path, "r", encoding="utf-8") as f:
            config = json.load(f)
            config["_config_file"] = file  # for logging/debugging
            configs.append(config)

    return configs
