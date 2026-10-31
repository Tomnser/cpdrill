import type { LibraryEntryView, LibraryVersionView } from "../api/client";

/** The version to show: the chosen one if it exists, else the current (latest) one. */
export function shownVersion(entry: LibraryEntryView, chosen: number | null): LibraryVersionView {
  // An entry exists only once it has a version, so `reduce` has something to start from.
  const versions = entry.versions;
  return versions.find((v) => v.version === chosen) ?? versions.reduce((a, b) => (b.version > a.version ? b : a));
}

/** The version before `version`, for "compare with previous". */
export function previousVersion(entry: LibraryEntryView, version: number): LibraryVersionView | undefined {
  return [...entry.versions].reverse().find((v) => v.version < version);
}

/** Anchor id for a section heading. */
export function sectionAnchor(section: string): string {
  return `section-${section.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
}
