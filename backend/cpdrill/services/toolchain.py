"""Compiler status per language, shown in the UI header."""

from __future__ import annotations

from collections.abc import Mapping

from cpdrill.core.languages.base import BuildProfile, Language, ProfileStatus
from cpdrill.services.views import ProfileView, ToolchainView


def toolchain_views(languages: Mapping[str, Language]) -> list[ToolchainView]:
    views = []
    for language in languages.values():
        status = language.status()
        views.append(
            ToolchainView(
                language=language.id,
                display_name=language.display_name,
                available=status.available,
                release=_profile(status.profiles[BuildProfile.RELEASE]),
                debug=_profile(status.profiles[BuildProfile.DEBUG]),
                warnings=list(status.warnings),
            )
        )
    return views


def _profile(status: ProfileStatus) -> ProfileView:
    return ProfileView(available=status.available, compiler=status.compiler, note=status.note)
