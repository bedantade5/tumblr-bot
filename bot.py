import sys
import json
import argparse
from datetime import datetime, timezone

import config
import persona
from tumblr_client import TumblrClient

logger = config.logger


def _save_to_history(post_text: str, post_id) -> None:
    history = []
    if config.POST_HISTORY_PATH.exists():
        try:
            with open(config.POST_HISTORY_PATH, "r", encoding="utf-8") as f:
                history = json.load(f)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Could not read existing history, starting fresh: %s", exc)
            history = []

    excerpt = post_text.strip().replace("\n", " ")[:140]
    history.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "post_id": post_id,
            "excerpt": excerpt,
        }
    )
    history = history[-config.MAX_HISTORY_ENTRIES:]

    with open(config.POST_HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def run(dry_run: bool = False) -> int:
    logger.info("=== Sunny bot run starting (dry_run=%s) ===", dry_run)

    try:
        post_text = persona.generate_post()
    except Exception:
        logger.exception("Failed to generate post content")
        return 1

    print("\n----- GENERATED POST -----\n")
    print(post_text)
    print("\n---------------------------\n")

    if dry_run:
        logger.info("Dry run enabled, skipping publish step")
        return 0

    try:
        client = TumblrClient()
        if not client.verify_credentials():
            logger.error("Aborting run due to invalid Tumblr credentials")
            return 1

        response = client.publish_post(post_text)
        _save_to_history(post_text, response.get("id"))
    except Exception:
        logger.exception("Failed to publish post to Tumblr")
        return 1

    logger.info("=== Sunny bot run completed successfully ===")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Sunny Tumblr bot once.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate a post and print it without publishing to Tumblr.",
    )
    args = parser.parse_args()

    exit_code = run(dry_run=args.dry_run)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
