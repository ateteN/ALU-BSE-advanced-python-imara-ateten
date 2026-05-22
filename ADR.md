# ADR-001: Pagination over Caching for the Financing Request Feed

## Context

Imara is a service that helps business owners and field agents in East Africa. A lot of these people use the service, on their phones but the connection is not very good and it is slow. As more merchants start using Imara, the lender-facing financing request feed will get bigger. Two performance options were available:

- **Pagination** on the financing request list endpoint
- **Caching** on a reference or fee endpoint

## Decision

I chose **page-number pagination** (20 records per page) on
`GET /api/financing/requests/` using Django REST Framework's
`PageNumberPagination`.

## Rationale
Pagination directly addresses the highest-risk performance bottleneck at MVP stage: an unbounded list response that grows with every new financing request. A lender reviewing requests on a 3G connection should never have to download the full dataset to see the latest submissions.

Caching a fee reference endpoint would help with repeat lookups of static data, but that endpoint does not exist in F1 scope and would address a smaller portion of the actual user journey.

## Consequences

**Improves:**
- Response payload size is bounded regardless of dataset growth
- Works well on low-bandwidth mobile connections (Peter's concern)
- The `count`, `next`, and `previous` envelope gives clients enough to build
  infinite scroll or paged UI without extra requests

**Makes harder:**
- Clients must handle pagination logic rather than receiving all records at once
- Page-based pagination can return inconsistent results if records are inserted
  between page fetches — cursor pagination would solve this in a later iteration

## Stakeholder fit
- **Peter** (performance) benefits most — bounded responses on slow connections
- **Amina** (maintainability) is served — DRF's built-in paginator keeps the
  code clean
- **David** (product progress) is neutral — pagination is invisible to end users
  when the dataset is small, and scales naturally as it grows

## Alternatives considered
- `CursorPagination` — more consistent under concurrent writes but harder to
  implement and explain at MVP stage; deferred to Formative 2
- Caching — appropriate for stable reference data; will be revisited if a fee
  calculator endpoint is added in later stages