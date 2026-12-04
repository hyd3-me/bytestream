"""Terminal-style REPL: input loop and state display."""

# path: client/repl.py

# --- Imports ---

from prompt_toolkit import PromptSession

# --- Public API ---


class Repl:
    def __init__(self, session):
        self.session = session
        self._prompt = PromptSession()

    async def run(self) -> None:
        while True:
            try:
                line = await self._prompt.prompt_async("> ")
            except EOFError:
                break
            except KeyboardInterrupt:
                continue
            if line.strip() == "/quit":
                break
