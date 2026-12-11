# PiGallery2

Directory-first photo and video gallery exposed at `https://gallery.<domain>`.

## Architecture

- **pigallery2** (`bpatrik/pigallery2`): Node/Angular app behind Traefik
  (`tinyauth-chain@file`, Tailscale-only, SSO via Pocket ID). Listens on port 80
  inside the container; no published ports.
- The host photo library is mounted **read-only** at `/app/data/images`. Every
  subdirectory is an album; PiGallery2 indexes the tree recursively and keeps the
  filesystem as the source of truth.
- State is split: `config.json` is a bind mount under
  `${NEXUS_DATA_DIRECTORY}/Config/pigallery2/config`, while the SQLite index and
  the thumbnail cache live in the named volumes `nexus-pigallery2-db` and
  `nexus-pigallery2-tmp`. Do not move the SQLite file to a macOS bind mount
  (virtiofs corrupts it).
- The image bundles `ffmpeg`, used for video thumbnails and transcoding.

## Media support

- Images: `jpg, jpeg, jpe, webp, png, gif, svg, avif, tiff` plus `jxl, dng, arw,
  heic` when the container's libvips build supports them.
- Videos: `mp4, ogg, ogv, webm` only. Transcoding to `mp4` and thumbnail
  generation go through `ffmpeg`/`ffprobe`.
- Not indexed: `mkv, avi, mov, m4v` and archive files (`zip`, `cbz`). Unpack
  archives if they should appear as albums.

## Operations

- First boot creates the `admin` / `admin` user. Change that password
  immediately in Settings; Tinyauth gates the route but does not replace the
  in-app account.
- New or moved files are not detected automatically. Run
  **Admin → Jobs → Indexing** (or wait for its schedule) after reorganising the
  library.
- Thumbnails are generated on demand at 320px WebP and cached in
  `nexus-pigallery2-tmp`; deleting that volume only costs a re-render.
- Watch out for the default 512M memory limit if you raise indexing concurrency
  or start transcoding large videos.

## Backups

`nexus-pigallery2-db` is a named volume outside Backrest's
`${NEXUS_DATA_DIRECTORY}/Config` mount. Everything in it is a rebuildable index,
so a rescan is an acceptable restore path. `config.json` is the only file worth
backing up and it lives on the bind mount.

## Secrets

None. The service uses PiGallery2's built-in user database; SSO is enforced by
Tinyauth at the edge.
