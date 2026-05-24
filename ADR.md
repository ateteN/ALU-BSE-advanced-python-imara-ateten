# ADR-001

## Summary

Imara is a service that helps business owners and field agents in East Africa. A lot of these people use the service, on their phones but the connection is not very good and it is slow. As more merchants start using Imara, the lender-facing financing request feed will get bigger. Two performance options were available:

- **Pagination** on the financing request list endpoint
- **Caching** on a reference or fee endpoint

## Decision

I chose **page-number pagination** (20 records per page) on `GET /api/financing/requests/` using django REST Framework's`PageNumberPagination`.

## Rationale
I believe that pagination addresses the highest-risk performance holdup at MVP stage; a list response that grows with every new financing request. A lender reviewing requests on a 3G connection should never have to download the full dataset to see the latest submissions.

## Consequences

**Improves:**
- The Response payload size is bounded regardless of the dataset growth
- It works well on low-bandwidth mobile connections (Peter's concern)
- The `count`, `next`, and `previous` envelope gives clients enough to build infinite scroll or paged UI without extra requests

**Makes harder:**
- Clients must handle pagination logic instead of receiving all records at once
- Page-based pagination can return inconsistent results if records are inserted
  between page fetches, but cursor pagination would solve this in a later implementation as i continue to build the project

## Stakeholder fit
- **Peter** (performance) benefits most bcz of bounded responses on slow connections
- **Amina** (maintainability) is served as well. the DRF's built-in paginator keeps the
  code clean
- **David** (product progress) pagination is invisible to end users when the dataset is small, and scales naturally as it grows

## Alternatives considered
- `CursorPagination` will be more consistent under concurrent writes but harder to
  implement and explain at MVP stage; so i will implement cursorpagination in the next formative. 
- Caching is appropriate for stable reference data; will be implemented in the next formative as well as i keep developing the project. 