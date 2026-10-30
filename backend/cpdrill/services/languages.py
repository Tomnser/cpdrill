"""Lookup of language plugins by id, with a clear error for unknown or unusable ones."""

from __future__ import annotations

from collections.abc import Mapping

from cpdrill.core.languages.base import BuildProfile, Language


class LanguageUnavailable(Exception):
    pass


def resolve_language(
    languages: Mapping[str, Language],
    language_id: str,
    profile: BuildProfile = BuildProfile.RELEASE,
) -> Language:
    language = languages.get(language_id)
    if language is None:
        raise LanguageUnavailable(f"unknown language {language_id!r}")
    status = language.status().profiles[profile]
    if not status.available:
        raise LanguageUnavailable(
            f"{language.display_name} {profile.value} builds are unavailable: {status.note}"
        )
    return language
