# Bootstrap 5.3.3 (self-hosted)

Served from the site instead of a CDN so pages still look right without
internet access (e.g. if venue Wi-Fi drops during a demo).

- Source: https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/
- Verified on download against the official SRI hashes (sha384) that the
  site previously used with the CDN.
- One change: the trailing `sourceMappingURL` comment was removed from both
  files, because the source maps aren't included and Django's production
  static-file build fails on references to missing files.
- Licence: MIT (notice kept at the top of each file).
