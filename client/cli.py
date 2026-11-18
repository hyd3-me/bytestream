"""Command-line interface for the client."""

# path: client/cli.py

# --- Imports ---

import argparse
import asyncio

import aioconsole

from client.network.config import ServerConfig, normalize_server_url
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
    args = parse_args()

    if args.server_url:
        url = normalize_server_url(args.server_url)
        config = ServerConfig(url=url)
    else:
        config = ServerConfig()

    async with SQLiteStorage(":memory:") as storage:
        async with ClientSession(storage, config) as session:
            await run_repl(session)


def parse_args(args: list[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", dest="server_url", default=None)
    parser.add_argument("--debug", action="store_true", default=False)
    return parser.parse_args(args)


if __name__ == "__main__":
    asyncio.run(main())
