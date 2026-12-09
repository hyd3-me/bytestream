"""Command-line interface for the client."""

# path: client/cli.py

# --- Imports ---

import argparse
import asyncio

import aioconsole

from client import repl
from client import session
from client.network import config as network_config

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
        server = network_config.ServerConfig(
            url=network_config.normalize_server_url(args.server_url)
        )
    else:
        server = network_config.ServerConfig()

    config = network_config.ClientConfig(server=server)

    async with session.open_session(config) as client_session:
        client_repl = repl.Repl(client_session)
        client_session.start_connecting()
        await client_repl.run()


def parse_args(args: list[str] | None = None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--server", dest="server_url", default=None)
    parser.add_argument("--debug", action="store_true", default=False)
    return parser.parse_args(args)


if __name__ == "__main__":
    asyncio.run(main())
