"""Terminal-style REPL: input loop and state display."""

# path: client/repl.py

# --- Imports ---

from prompt_toolkit import PromptSession

# --- Public API ---


class Repl:
    def __init__(self, session):
        self.session = session
        self._prompt = PromptSession(bottom_toolbar=self._render_toolbar)
        self.session.on_state_change(self._on_state_change)
        self.session.default_transport.on_state_change(self._on_state_change)

    def _on_state_change(self, _state) -> None:
        self._prompt.app.invalidate()

    def _render_toolbar(self) -> str:
        return (
            f"net: {self.session.default_transport.state.value}"
            f" | auth: {self.session.state.value}"
        )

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
