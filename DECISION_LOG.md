# Descicion Log 

This log records the descicions that i made before implementing the compliance retrofit. Each one will explain the risk i adressed, the trade off i made, and who benefits, and what is going to be deferred. 

## Descicion 1: JWT for API consumers

- **Risk adressed:**

The F1 system had no authentication, so any caller could create merchants, submit financing requests, and even list all lender-facing data without identifying themselves which put us at risk of fraud.

- **Decision:**

    - API consumers authenticate through JWT access tokens at `/api/auth/token`. (ex of these consumers include: merchants, lenders, and field agents.)

    - An internal staff dashboard route that is protected by Django session authentication.

- **Trade-off:**

JWTs are stateless, so a token cannot be invalidated before expiry without a blocklist. This aligns with MVP compliance because tokens are shortlives and the fraud risk is lower than not having any authentication at all. 

- **Who benefits?**

    - Neema (compliance): every request is now tied to an identity. 
    - Amina (arhitecture): simple jwt slots into DRF without rwwriting views.
    - David(growth): merchant-facing token flows adds less friction.

- **Decision deferred:**

Token blocklisting on logut, OAuth2/third-party SSO, MFA.



## Decision 2: Role Based Access with Object Aware Enforcement. 

- Risk adressed:

Without role separation, a merhcnat could view another merchant's financing requests, or a field agent could approve a loan. 

- Decision:

Four roles are defined on the user profile: `merchant`, `lender_partner`, `compliance_admin`, and `field_staff`. Enforcement is object aware, meaning a merchant can only read and create their own financing requests, not those of other merchants. Lender partners can list all requests. Compliance admins have read access across all records plus audit log visibility.

- Trade-offs:

Object level permission checks adds a databse lookup on every restricted view. Row-level security at the databse layer would be more robust but out of scope for this retrofit. 

- who benefits?

1. Neema (compliance): Role separation is now proved and auditable.
2. Amina (architecture): permissions live in reusable `permissions.py` module, not scattered accorss views.

- decision deferred:

Attribute-based access control(ABAC), delegated permissions, multi-tenancy boundaries between lender organisations. 

## Decision 3: Audit Logging for sensitive Record Access, Privacy Safe Serialization

- Risk adressed:

Internal auditors had no visibility into who accessed sensitive financial records. There was also no control over which fields were exposed in API responses (contact emails and full financing amounts were returned to all callers)

- Decision:

1. An Auditlog model records every read or write on sensitive records (merchant profiles, financing requests) including the acting user, timestamp, action type, and target object

2. Serializers exposes a reduced field set by default; compliance admin serializers expose the ful record. This prevents accidental data leakage through the standard API surface.

- Trade-off:

Audit log writes add a small overhead to every sensitive request. we use `bulk_create` batching for reads on list endpoints to keep this manageable. The log is append-only by design, so there is no delete endpint, which satisfies the basic temper-evidence requirements. 

- Who benefits:

1. Neema(compliance): access history is now retrievable for regulatory review. 
2. Auditors: the log answres "who accessed what and when?" without needing database level query logs

- Decision deferred

Log Shipping to an external SIEM, field-level encryption at rest, GDPR right-to-erasure workflow, log rotation policy.