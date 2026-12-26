Hexplore Online Play
====================

This folder holds the source package (`hexplore_online`) for Hexplore's optional
Online Play add-on.

- Nothing in `hexmap/` imports `hexplore_online`. Hexplore discovers it only if
  `addons/hexplore_online/` is present at startup, registering menus, requests,
  and pages through `hexmap/addons.py`.
- Running `python dev-tools/build_online.py` deterministically packages this folder
  into `dist/hexplore-online.zip` and prints its SHA-256 checksum.
- Users install it via Help > Install Online Play... (or remove it via
  Help > Remove Online Play...).
