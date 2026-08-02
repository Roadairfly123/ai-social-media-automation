import argparse
import json
from datetime import date

from social_automation.config import Settings
from social_automation.logging_utils import configure_logging
from social_automation.pipeline import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and publish today's branded social post")
    parser.add_argument("--date", help="Override the posting date (YYYY-MM-DD)")
    parser.add_argument("--dry-run", action="store_true", help="Override DRY_RUN and never upload or publish")
    args = parser.parse_args()
    settings = Settings.from_env()
    if args.dry_run:
        object.__setattr__(settings, "dry_run", True)
    configure_logging(settings.log_level)
    result = run(settings, date.fromisoformat(args.date) if args.date else None)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

