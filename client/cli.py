"""Command-line interface for the client."""

# path: client/cli.py

# --- Imports ---

import argparse
import asyncio

from client import logging_setup
from client import repl
from client import session
from client.network import config as network_config

# --- Public API ---


async def main() -> None:
    args = parse_args()

    if args.server_url:
        server = network_config.ServerConfig(
            url=network_config.normalize_server_url(args.server_url)
        )
    else:
        server = network_config.ServerConfig()

    config = network_config.ClientConfig(server=server, debug=args.debug)

    with logging_setup.terminal_logging():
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
