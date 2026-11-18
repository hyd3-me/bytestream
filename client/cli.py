"""Command-line interface for the client."""

# path: client/cli.py

# --- Imports ---

import argparse

import aioconsole

from client.network.config import ServerConfig
from client.session import ClientSession
from client.storage.sqlite import SQLiteStorage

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
    async with SQLiteStorage(":memory:") as storage:
        config = ServerConfig()
        async with ClientSession(storage, config) as session:
            await run_repl(session)


def parse_args(args: list[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", dest="server_url", default=None)
    parser.add_argument("--debug", action="store_true", default=False)
    return parser.parse_args(args)
