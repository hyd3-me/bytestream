"""Command-line interface for the client."""

# path: client/cli.py

# --- Imports ---

import aioconsole

from client.session import ClientSession

# --- Public API ---


async def run_repl(client_session) -> None:
    while True:
        try:
            line = await aioconsole.ainput("> ")
        except EOFError:
            break

        line = line.strip()
        if not line:
            continue

        if line == "/quit":
            break


async def main() -> None:
    pass
