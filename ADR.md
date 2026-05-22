# ADR-001: Pagination over Caching for the Financing Request Feed

## Status
Accepted

## Context
Imara serves small merchants and field agents in East Africa, many of whom access
the platform over unstable mobile data connections with limited bandwidth. The
lender-facing financing request feed could grow large quickly as merchant adoption
increases. Two performance options were available for the MVP:

- **Pagination** on the financing request list endpoint
- **Caching** on a reference/fee endpoint

## Decision
We chose **page-number pagination** (20 records per page) on `GET /api/financing/requests/`
using Django REST Framework's `PageNumberPagination`.

## Rationale
Pagination directly addresses the highest-risk performance bottleneck at MVP stage:
an unbounded list response that grows with every new financing request. A lender
reviewing requests on a 3G connection should never have to download the full
dataset to see the latest submissions.

Caching a fee reference endpoint would benefit repeat lookups of static data, but
that endpoint does not exist in the F1 scope and would have addressed a smaller
surface area of the actual user journey.

## Consequences

**Improves:**
- Response payload size is bounded regardless of dataset growth
- Works well on low-bandwidth mobile connections (Peter's concern)
- The `count`, `next`, and `previous` envelope gives clients enough to build
  infinite scroll or paged UI without extra requests

**Makes harder:**
- Clients must handle pagination logic rather than receiving all records at once
- Page-based pagination can return inconsistent results if records are inserted
  between page fetches (cursor pagination would solve this in a later iteration)

## Stakeholder fit
- **Peter** (performance) benefits most — bounded responses on slow connections
- **Amina** (maintainability) is served — DRF's built-in paginator keeps the code clean
- **David** (product progress) is neutral — pagination is invisible to end users
  when the dataset is small, and scales naturally as it grows

## Alternatives considered
- `CursorPagination` — more consistent under concurrent writes but harder to
  implement and explain at MVP stage; deferred to Formative 2
- Caching — appropriate for stable reference data; will be revisited if a fee
  calculator endpoint is added in later stages