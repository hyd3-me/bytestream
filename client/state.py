"""Shared observable state machinery."""

# path: client/state.py

# --- Public API ---


class StateObservable:
    """Mixin providing subscribe-and-notify state changes with deduplication."""

    def _init_observable(self, initial_state) -> None:
        self.state = initial_state
        self._state_callbacks = []

    def on_state_change(self, callback) -> None:
        self._state_callbacks.append(callback)

    def _set_state(self, new_state) -> None:
        if new_state == self.state:
            return
        self.state = new_state
        for callback in self._state_callbacks:
            callback(new_state)
