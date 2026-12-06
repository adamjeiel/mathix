# 0001 - The disk is the source of truth

Status: accepted (2026-12-03, decided by the project owner)

## Decision
Folders and `.md` files on disk are the library. Mathix must never lock the user
into the app: no hidden database is required to see or edit notes.

## Consequences
- The sidebar reads the real filesystem (QFileSystemModel).
- Creating, renaming and deleting notes/folders act on real files. Delete moves
  to the system trash (QFile.moveToTrash), never a permanent delete.
- JSON metadata in `.mathix/` holds only extras (tag colors, favorites, optional
  ordering). If it disagrees with the disk, the disk wins.
- The JSON folder/note/tag repositories and services that mirrored the structure were
  removed (2026-12-04), not repaired. Only the registry of libraries remains.
