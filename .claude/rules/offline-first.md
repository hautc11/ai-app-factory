# Rule: Offline-first, no dedicated backend

- All core functionality must work with no network connection.
- Persistence is on-device (Room/SQLite, DataStore, files). No dedicated server is built or assumed.
- Features of the reference app that depend on its backend must be resolved in P2 as one of:
  local re-implementation, on-device import/export, optional third-party/public service with graceful
  offline degradation, or explicit descoping — each recorded in the functional spec and approved at G1.
- No analytics, ads or tracking SDKs unless explicitly approved at G3.
- The `INTERNET` permission is omitted unless a G3-approved feature requires it.
