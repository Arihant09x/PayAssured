# Public asset QR access

## Data flow

An administrator requests public access from an asset detail page. The API generates a 32-byte cryptographically random URL-safe token, stores its SHA-256 digest and enabled/created metadata, and returns the public URL plus QR PNG bytes encoded for the authenticated response. The raw token is not stored. Regenerating access replaces the digest, so older links stop resolving. Disable clears the digest and marks access disabled.

The QR opens `/public/assets/{token}` in the frontend. That page requests `/api/v1/public/assets/{token}` without requiring login. The API response uses a separate allowlist schema: asset name, category, brand, model, status, warranty expiry and last update. Asset code is excluded by default and can be explicitly enabled with `PUBLIC_ASSET_CODE_ENABLED=true`. The schema excludes serial number, employee information, notes, database identifiers and audit data. Invalid or disabled tokens return 404 and responses are marked `no-store` and `noindex`.

## Deployment

Set backend `FRONTEND_URL` to the deployed public HTTPS origin before issuing QR labels. Never use localhost/private addresses for externally shared codes. Local QR access only works on the machine/browser that can reach that configured address. The QR feature is not externally verified until a real public deployment is scanned from an unauthenticated device.

## Database migration

Run `cd backend; alembic upgrade head` to apply `0003_public_asset_qr`. The migration adds a unique nullable token hash, enabled flag, creation time and revocation time without dropping existing tables. Verify against a disposable database before production. Take the normal database backup before production migration.

## Security notes

Tokens have 256 bits of entropy and are stored only as SHA-256 hashes. Admin role is required to issue or revoke. Public lookup has a conservative field allowlist and returns the same 404 outcome for unknown or disabled tokens. Add distributed rate limiting at the API gateway or hosting edge before public launch; application-level rate limiting is not currently configured. HTTPS is required for production.
