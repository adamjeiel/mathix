"""Application bootstrap for Mathix.

The module currently provides only the minimal startup scaffolding required by
the foundation stage. It deliberately avoids creating the main window, editor,
or any product feature; those belong to later implementation phases described
in ``ARCHITECTURE.md``.

Keeping the bootstrap small makes it easy for future agents to extend the
startup sequence in one well-understood place while preserving the documented
architectural boundaries. Notably, this module does not import PySide6 yet, so
the package can be validated in a minimal environment before the GUI stack is
introduced.
"""

from __future__ import annotations

# Import package metadata so the bootstrap can report the current version and
# development status without duplicating literals across modules.
from mathix import __app_name__, __status__, __version__


def main() -> int:
    """Run the Mathix bootstrap and return a process exit code.

    Returns:
        ``0`` when the bootstrap completes successfully. Non-zero values are
        reserved for future failure modes so callers can react to startup
        problems without parsing log output.
    """

    # Report the current development stage to the terminal. This is the only
    # behavior implemented at the foundation stage, and it exists to make the
    # unfinished state explicit rather than pretending the GUI already works.
    print(f"{__app_name__} {__version__} (development status: {__status__})")
    print("Foundation stage: the graphical application is not implemented yet.")

    # Return a success status because the bootstrap itself performed its job.
    # Later phases will replace this with real Qt initialization and event-loop
    # startup while keeping the same return-code contract.
    return 0
