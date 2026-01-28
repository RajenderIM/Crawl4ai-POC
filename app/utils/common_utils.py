"""
Common utility helpers for crawler system
"""

import os
import json
from typing import Dict, Any, List


class ConfigManager:
    """Manage configuration files and templates"""

    @staticmethod
    def create_config_template(name: str, domain: str, seed_urls: List[str]) -> Dict[str, Any]:
        return {
            "name": name,
            "domain": domain,
            "description": f"Configuration for {domain}",
            "seed_urls": seed_urls,
            "pages": [
                {
                    "page_type": "directory",
                    "url_pattern": f"https://{domain}/*",
                    "extraction": {
                        "method": "css_selector",
                        "css_selectors": {
                            "title": "h1",
                            "content": "div.content"
                        }
                    },
                    "javascript_enabled": True
                }
            ],
            "max_workers": 2,
            "rate_limit_seconds": 1.0,
            "output_format": "json",
            "output_directory": "data"
        }

    @staticmethod
    def validate_config_file(config_path: str):
        try:
            if not os.path.exists(config_path):
                return False, f"Configuration file not found: {config_path}"

            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)

            required_fields = ['name', 'domain', 'seed_urls', 'pages']
            for field in required_fields:
                if field not in config:
                    return False, f"Missing required field: {field}"

            if not config['seed_urls']:
                return False, "seed_urls cannot be empty"

            if not config['pages']:
                return False, "pages cannot be empty"

            return True, "Configuration is valid"

        except json.JSONDecodeError as e:
            return False, f"Invalid JSON: {str(e)}"
        except Exception as e:
            return False, f"Validation error: {str(e)}"


class EnvironmentHelper:
    """Check environment and dependencies"""

    @staticmethod
    def check_required_modules():
        required = {
            'crawl4ai': 'crawl4ai',
            'lxml': 'lxml',
            'pydantic': 'pydantic',
            'aiohttp': 'aiohttp'
        }

        results = {}
        for name, module in required.items():
            try:
                __import__(module)
                results[name] = True
            except ImportError:
                results[name] = False

        return results

    @staticmethod
    def print_environment_status():
        print("\nEnvironment Check")
        print("-" * 40)

        modules = EnvironmentHelper.check_required_modules()
        all_ok = True

        for name, installed in modules.items():
            status = "✓" if installed else "✗"
            print(f"{status} {name}")
            if not installed:
                all_ok = False

        if all_ok:
            print("\n✓ All required modules are installed")
        else:
            print("\n✗ Some modules are missing. Install with:")
            print("   pip install crawl4ai lxml pydantic aiohttp")

        print("-" * 40)
