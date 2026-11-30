"""
Per-match configuration files for custom-bot matches.

A match can carry one configuration file for the opponent bot: the lab
writes its content into the opponent's working directory inside the
container and tells the bot where that file is.  The lab assumes nothing
about the bot -- any bot that can read a file from its working directory
can use it, and no bot in particular is baked in here.

The file is written into the match's own run directory
(``aiarena/runs/<match_id>/``), so it belongs to that match alone: the
next match writes its own copy, and the bot's live source is never
touched.  That is what keeps one match's configuration out of the next
one.

The conventions a bot can rely on:

* the file is called ``match_config`` and sits next to the bot's entry
  point (``/bots/<bot>/match_config``),
* ``TEST_LAB_MATCH_CONFIG`` holds the path of that file inside the
  container, for bots that would rather ask than assume.

Content that looks like JSON (it starts with ``{`` or ``[``) has to parse
as JSON; anything else is passed through as plain text.
"""

from __future__ import annotations

import json
import os

#: Name of the config file inside the bot's working directory.
CONFIG_FILENAME = 'match_config'

#: Environment variable holding the path of the config file in the container.
CONFIG_ENV_VAR = 'TEST_LAB_MATCH_CONFIG'


def validate(content: str) -> str | None:
    """Return an error message when *content* cannot be used, else ``None``.

    Content that looks like JSON (it starts with ``{`` or ``[``) must
    parse as JSON -- a broken scenario file is a mistake worth catching
    before the match starts, not a mystery halfway through a game.
    Everything else is free-form text and is accepted as it is.
    """
    stripped = content.strip()
    if not stripped or stripped[0] not in '{[':
        return None
    try:
        json.loads(stripped)
    except json.JSONDecodeError as exc:
        return (
            f'the content looks like JSON but does not parse: {exc.msg} '
            f'(line {exc.lineno}, column {exc.colno})'
        )
    return None


def write_config_file(run_dir: str, content: str) -> str:
    """Write *content* into *run_dir* and return the path of the file.

    The file is written verbatim -- no reformatting, no added newline --
    so the bot reads exactly what was handed to the lab.
    """
    path = os.path.join(run_dir, CONFIG_FILENAME)
    with open(path, 'w', encoding='utf-8', newline='') as handle:
        handle.write(content)
    return path


def container_path(bot_dir_name: str) -> str:
    """Return the path of the config file inside the bot's container."""
    return f'/bots/{bot_dir_name}/{CONFIG_FILENAME}'
