# Offline-first development

- All in-scope functionality works without a network connection; persistence is on-device
  (Room/SQLite, DataStore, app files). No dedicated backend is built or assumed.
- Do not add an **external service dependency** — network API, cloud service, remote config, analytics,
  ads, crash reporting, network-backed SDK, or the `INTERNET` permission — unless it is explicitly
  approved: recorded as a `DEC` (category `dependency`) and approved at G1/G3, or later through an approved `CR`.
- Any approved online feature degrades gracefully offline and is optional for core use.
- Reference features that depend on a backend are resolved in the spec (P2) as: local implementation,
  on-device import/export, approved optional service, or descoped.
