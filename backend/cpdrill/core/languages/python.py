"""Python language plugin: interface only, so the Language protocol is proven language-agnostic.

The Python track is out of scope for v1. Adding it means implementing `build` (byte-compile
and return `(sys.executable, main.py)` as the command) and adding `starter.py` / `harness.py`
files to exercises; tests are stdin/stdout and need no change.
"""

from __future__ import annotations

from cpdrill.core.languages.base import (
    BuildProfile,
    BuildRequest,
    BuildResult,
    ProfileStatus,
    ToolchainStatus,
)

NOT_IMPLEMENTED = "the Python track is not implemented in v1"


class PythonLanguage:
    id = "python"
    display_name = "Python 3"
    source_ext = ".py"

    def status(self) -> ToolchainStatus:
        unavailable = ProfileStatus(available=False, compiler=None, note=NOT_IMPLEMENTED)
        return ToolchainStatus(
            self.id, False, {profile: unavailable for profile in BuildProfile}, (NOT_IMPLEMENTED,)
        )

    def build(self, request: BuildRequest) -> BuildResult:
        raise NotImplementedError(NOT_IMPLEMENTED)
