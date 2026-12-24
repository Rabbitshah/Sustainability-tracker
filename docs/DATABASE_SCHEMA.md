# EcoTracker: Database schema

PostgreSQL 16 (SQLite only if `DATABASE_URL` is empty, local fallback). Source: `backend/core/models.py`, migrations 0001 to 0008. Written 2026-12-13.

## Tables
### auth_user (Django built-in)
Email is stored lowercase and used as `username`. Password is hashed by Django.

### core_company
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| owner_id | FK auth_user, CASCADE, null allowed | One company per user in practice |
| name | varchar(200) | `<email prefix>'s Company` |
| industry | varchar(100), null | unused |
| country | varchar(100) | default `India` |
| created_at | timestamptz | auto |

### core_emissionrecord
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| company_id | FK core_company, CASCADE | Isolation key |
| date | date | Not later than UTC today + 1 day |
| category | varchar(100) | One of `energy, fuel, waste, transport, water` (checked in the serializer, not by a DB constraint) |
| value | decimal(12,4) | Quantity, greater than 0, at most 1,000,000 (checked in the serializer) |
| unit | varchar(20) | Filled from the category |
| co2e_impact | decimal(12,5) | kg CO2e, server-calculated, read-only for clients |
| created_at | timestamptz | auto |

### core_uploadedfile
| Column | Type | Notes |
|---|---|---|
| id | bigint PK | |
| company_id | FK core_company, CASCADE | |
| file | varchar (path under `uploads/`) | CSV, max 2 MB |
| file_type | varchar(50) | forced to `csv` by the server |
| uploaded_at | timestamptz | auto |
| status | varchar(10) | pending, processed, failed |
| error | text | failure reason |
| rows_imported | integer, unsigned | |

## Relationships
`auth_user 1 - n core_company 1 - n core_emissionrecord` and `core_company 1 - n core_uploadedfile`. Deleting a user deletes their companies, records and file rows (CASCADE). Uploaded file bytes on disk are not removed by this.

## Indexes
Only the primary keys and the automatic foreign-key indexes. No index on `(company_id, date)`. Fine for hundreds of rows per user; add one if queries get slow (not measured, verify).

## Auth flows
- Register: validate email (case-insensitive unique) and password (Django validators) -> create user + company -> return access and refresh tokens.
- Login: email lowercased, SimpleJWT returns tokens. Refresh: new access token. A failed refresh logs the browser out only on a real 401.
- Every API view defaults to `IsAuthenticated`; querysets filter by `company__owner = request.user`.

## Migration rules
- Never edit an applied migration. CI runs `makemigrations --check --dry-run`; a model change without a migration fails CI.
- Migrations run at API container start (single instance only).
- Changing a factor does not recompute old rows (by design). A bulk recompute would need its own reviewed migration.
- Demo data: `seed_demo` deletes and recreates only `demo@example.com`'s records (about 96 rows) at every start.
