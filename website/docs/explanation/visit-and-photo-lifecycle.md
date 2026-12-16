# How visits and photos are stored

A case number identifies a patient within its hospital or configured location. Two locations can issue the same case number. Location context keeps those histories distinct when a reviewer can access both.

An additional photo set for the same case on the same clinic day can reuse the visit number. In workspace capture, the treating doctor and OPD or camp must also match. The clinic's configured time zone determines the day. Earlier photographs remain available alongside the retakes.

PROGNOS validates and compresses photos and removes image metadata. PostgreSQL stores the visit information, photo references, and thumbnails. Full photos are stored privately. Where workspace Google Drive is configured, the workspace's verified private Drive folder holds its full photos.

![Data connections from Django on Render to Neon PostgreSQL over pooled and direct TLS connections and to private Google Drive for full photographs](../_assets/data-connections.svg)

Thumbnails let record lists and comparison pages render without opening every full photo. Opening a photograph or comparing a selected pair retrieves the images through the app's permission checks. Zoom, pan, and rotation change the current view while preserving the stored photo.
