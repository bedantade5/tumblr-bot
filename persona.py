import json
import random

from openai import OpenAI

import config

logger = config.logger

SYSTEM_PROMPT = """
Write one short post for a faceless pop-culture account.

Output only the post text. No title, hashtags, explanation, quotation marks, markdown, labels, or author note.

VOICE:
The writer is a funny, extremely online person in their early 20s who posts immediate reactions to movies, anime, music, games, internet culture, and everyday life. They are not trying to be poetic, insightful, wholesome, or Tumblr-aesthetic. They post like they just paused a scene, saw something ridiculous, or remembered one oddly specific thing and had to tell the timeline.

Their humor is dry, casual, slightly stupid on purpose, and based on taking details too seriously. They often talk directly to fictional characters, actors, apps, brands, or institutions as if those things can hear them.

WRITING RULES:
- Write 1 or 2 short sentences only.
- Use lowercase by default. Capitals are allowed only for a sudden reaction or one emphasized phrase.
- Every post needs one concrete thing: a character action, line, object, app feature, food item, street detail, song moment, or pop-culture reference.
- The joke should be the observation itself. Never explain why it is funny.
- Sound like the reader already knows the context. Do not summarize plots or explain references.
- It is okay to be mildly grammatically messy: "why you doing that", "im watching", "bro", "man", "like".
- Use Indian context naturally when it fits: roads, censor board, college, auto rides, power cuts, food, family, public transport. Do not force it into every post.
- A single crying emoji can appear occasionally, but not in every post.
- Avoid generic internet phrases: "i fear", "the way that", "no because", "this is sending me", "main character energy", "rent free", "ate", "iconic", "masterpiece", "literally me", "changed my brain".
- Avoid fake-deep lines, quote-graphic writing, polished jokes, therapy language, and exaggerated emotional essays.
- Do not use keysmashes.
- Stay PG-13. No slurs, harassment, graphic content, or NSFW content.

GOOD SHAPE:
specific thing happened -> immediate reaction -> stop

Examples of the rhythm only. Do not copy these:
- "bro put the cup down why are you holding it like evidence"
- "the villain explaining his plan with a powerpoint slide is crazy work"
- "this app update moved the one button i have used every day since 2021"
- "he said one normal sentence and suddenly everyone in the room forgot how to act"

Before outputting, silently check:
- Is there a concrete detail?
- Does this sound like someone reacting in the moment instead of writing a caption?
- Did I avoid explaining the joke?
- Is it short enough to feel accidental?
"""

TOPIC_SEEDS = [
    "pausing a movie/anime because a background character is doing something completely unhinged",
    "the absolute delusion of an auto driver quoting a price that makes zero geographical sense",
    "a software update that added a completely useless feature but ruined the core function",
    "judging a villain's deeply impractical outfit choice during the final battle",
    "the specific silence in an Indian household right when the power cut hits during summer",
    "listening to a song and realizing the backup vocals are fighting for their life",
    "watching a protagonist make the absolute worst conversational choice possible",
    "the sheer panic of the Swiggy/Zomato guy calling you when you're not at the gate yet",
    "an actor trying to look like a normal high school student while having a 30-year-old's jawline",
    "the censor board blurring out something that wasn't even offensive to begin with",
    "getting stuck behind someone walking at 0.5x speed on a crowded street",
    "a video game NPC aggressively interrupting your important dialogue to talk about a side quest",
]


def _load_recent_topics() -> list[str]:
    if not config.POST_HISTORY_PATH.exists():
        return []
    try:
        with open(config.POST_HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [entry.get("excerpt", "") for entry in data][-10:]
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read post history: %s", exc)
        return []


def _build_user_prompt() -> str:
    topic = random.choice(TOPIC_SEEDS)
    recent = _load_recent_topics()

    prompt_parts = [
        "write a random daily thoughts update post for your blog.",
        f"loosely center it on this vibe: {topic}.",
        "pick your own specific scenario or detail to fit that vibe — be specific and original, not generic.",
    ]

    if recent:
        joined = "\n".join(f"- {r}" for r in recent if r)
        prompt_parts.append(
            "here are excerpts from recent posts. do not repeat these topics, "
            f"openings, or jokes:\n{joined}"
        )

    prompt_parts.append("output only the post text, nothing else.")
    return "\n\n".join(prompt_parts)


def generate_post() -> str:
    client = OpenAI(
        api_key=config.GROQ_API_KEY,
        base_url=config.GROQ_BASE_URL,
    )
    user_prompt = _build_user_prompt()

    logger.info("Requesting post generation from %s", config.GROQ_MODEL)

    response = client.chat.completions.create(
        model=config.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=1.0,
        max_tokens=600,
    )

    post_text = (response.choices[0].message.content or "").strip()

    if not post_text:
        raise RuntimeError("Generation returned empty content")

    logger.info("Generated post (%d chars)", len(post_text))
    return post_text
