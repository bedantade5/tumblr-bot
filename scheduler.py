import json
import random
import time
from datetime import datetime, date, timedelta

import config
import bot

logger = config.logger

CHECK_INTERVAL_SECONDS = 30
MISSED_SLOT_GRACE_MINUTES = 2


def _generate_times_for_today() -> list[str]:
    count = random.randint(config.POSTS_PER_DAY_MIN, config.POSTS_PER_DAY_MAX)

    window_start = config.ACTIVE_HOUR_START * 60
    window_end = config.ACTIVE_HOUR_END * 60
    min_gap = config.MIN_GAP_MINUTES

    available_minutes = list(range(window_start, window_end + 1))

    # Prevent impossible configurations.
    max_possible_posts = 1 + (window_end - window_start) // min_gap
    if count > max_possible_posts:
        logger.warning(
            "Requested %d posts, but only %d fit in the active window with a %d-minute gap. "
            "Using %d posts instead.",
            count,
            max_possible_posts,
            min_gap,
            max_possible_posts,
        )
        count = max_possible_posts

    for _ in range(500):
        minutes = sorted(random.sample(available_minutes, count))

        if all(
            later - earlier >= min_gap
            for earlier, later in zip(minutes, minutes[1:])
        ):
            return [
                f"{hour:02d}:{minute:02d}"
                for total_minutes in minutes
                for hour, minute in [divmod(total_minutes, 60)]
            ]

    # Reliable fallback: evenly spread the posts across the allowed window.
    if count == 1:
        minutes = [random.randint(window_start, window_end)]
    else:
        usable_end = window_end - min_gap * (count - 1)
        first_slot = random.randint(window_start, usable_end)
        minutes = [
            first_slot + index * min_gap
            for index in range(count)
        ]

    return [
        f"{hour:02d}:{minute:02d}"
        for total_minutes in minutes
        for hour, minute in [divmod(total_minutes, 60)]
    ]


def _load_state() -> dict:
    if not config.SCHEDULE_STATE_PATH.exists():
        return {}

    try:
        with open(config.SCHEDULE_STATE_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, dict):
            logger.warning("Schedule state is invalid. Starting fresh.")
            return {}

        return data

    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read schedule state, starting fresh: %s", exc)
        return {}


def _save_state(state: dict) -> None:
    with open(config.SCHEDULE_STATE_PATH, "w", encoding="utf-8") as file:
        json.dump(state, file, indent=2)


def _ensure_today_schedule(state: dict) -> dict:
    today_str = date.today().isoformat()

    if state.get("date") != today_str:
        times = _generate_times_for_today()

        state = {
            "date": today_str,
            "times": times,
            "fired": [],
        }

        _save_state(state)

        logger.info(
            "Generated %d post times for %s: %s",
            len(times),
            today_str,
            ", ".join(times),
        )

    return state


def _run_due_posts(state: dict) -> dict:
    now = datetime.now()
    today_str = date.today().isoformat()
    grace_period = timedelta(minutes=MISSED_SLOT_GRACE_MINUTES)

    for slot in state["times"]:
        if slot in state["fired"]:
            continue

        slot_time = datetime.strptime(slot, "%H:%M").time()
        slot_datetime = datetime.combine(date.today(), slot_time)

        # Post only if the scheduled time is happening now or happened very recently.
        if slot_datetime <= now <= slot_datetime + grace_period:
            logger.info("Triggering scheduled post for slot %s", slot)

            try:
                exit_code = bot.run(dry_run=False)
                logger.info(
                    "Scheduled post finished with exit code %d",
                    exit_code,
                )
            except Exception:
                logger.exception(
                    "Unexpected error running scheduled post for slot %s",
                    slot,
                )

            state["fired"].append(slot)
            state["date"] = today_str
            _save_state(state)

        # Do not spam-post old slots if you start the scheduler late.
        elif now > slot_datetime + grace_period:
            logger.warning(
                "Skipping missed slot %s because the scheduler started too late",
                slot,
            )

            state["fired"].append(slot)
            state["date"] = today_str
            _save_state(state)

    return state


def main() -> None:
    logger.info("=== Sunny scheduler starting ===")
    logger.info(
        "Config: %d-%d posts/day, active window %02d:00-%02d:00, min gap %d min",
        config.POSTS_PER_DAY_MIN,
        config.POSTS_PER_DAY_MAX,
        config.ACTIVE_HOUR_START,
        config.ACTIVE_HOUR_END,
        config.MIN_GAP_MINUTES,
    )

    state = _load_state()
    state = _ensure_today_schedule(state)

    try:
        while True:
            state = _ensure_today_schedule(state)
            state = _run_due_posts(state)
            time.sleep(CHECK_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        logger.info("=== Sunny scheduler stopped by user ===")


if __name__ == "__main__":
    main()