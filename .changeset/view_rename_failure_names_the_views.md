---
default: patch
---

# A failed view rename raises DispatchError

When the catalog rejected a view rename, saltation surfaced a raw `requests.HTTPError`. It now raises `DispatchError` naming the source and target views and the HTTP status and response body, like the other catalog failures.
