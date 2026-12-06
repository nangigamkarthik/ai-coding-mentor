# Defensive Python and OWASP guidance

Validate inputs at trust boundaries. Keep SQL statements separate from data by using the database driver's parameter-binding API. Use allowlists when selecting identifiers that cannot be bound as parameters.

Store credentials in a secret manager or runtime configuration. Restrict credentials to the permissions they need, rotate credentials that are exposed, and keep secrets out of application logs.

Prefer data-only formats for untrusted inputs and use libraries that parse the required format without executing code. Treat paths, network responses, and configuration from unknown sources as untrusted.
