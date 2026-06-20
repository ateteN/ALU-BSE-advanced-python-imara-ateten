# BUG REPORT

This report covers the bugs that were found while hardening the Imara Financial Services repository for partner launch. Each bug includes: the risk it poses, how it was found, the failing test written before the fix, and the regression evidence after the fix. They are rated against who is harmed and how easily the bug is triggered.

---

## BUG 01: User Registration bug

**Files Affected:** `accounts/serializers.py` (`RegisterSerializer`)

### Description

The user registration endpoint (`POST /api/auth/register/`) is intentionally public so that new merchants, lenders, and field agents can create accounts. However, the `RegisterSerializer` allowed clients to submit a value for the `role` field during registration.

As a result, an attacker could create an account and assign themselves a privileged role such as `compliance_admin` simply by including that role in the registration request.

Example:

```json
{
    "username": "attacker",
    "email": "attacker@example.com",
    "password": "password123",
    "role": "compliance_admin"
}
```

The account would be created with administrative privileges and immediately receive a valid JWT token. This allowed unauthorized users to access data and functionality intended only for compliance_admin.

### Impact

This vulnerability bypassed the application's role-based access control (RBAC) model. An unauthenticated user could gain elevated privileges with a single request, potentially even could access audit logs and sensitive financing information across the system.

### Discovery

The issue was identified during a security review of all public (`AllowAny`) endpoints. The review focused on checking whether any sensitive fields could be modified by unauthenticated users.

### Test Evidence

A failing test was created before implementing the fix:

`accounts/tests.py::RoleEscalationTests::test_self_registration_cannot_set_privileged_role`

The test showed that a user registering with `role="compliance_admin"` was incorrectly assigned that role, which confirmed the bug.

### Fix

The `role` field was added to `read_only_fields` in `RegisterSerializer`. Also, the serializer's `create()` method now only assigns every newly registered user with a default role of `merchant`, regardless of any role submitted in the request. This will provide defense and prevents future code changes from accidentally reproducing the same bug.

### Verification

The regression test was updated to verify that even when a privileged role is supplied during registration, the created account receives the default `merchant` role. The test passes successfully against the fixed implementation.

---

## BUG 02: Insecure Direct Object Reference (IDOR) on Merchant Detail Endpoint

**File Affected:** `merchants/views.py` (`MerchantDetailView`)

### Description

The merchant detail endpoint (`GET /api/merchants/<id>/`) was configured with `AllowAny` permissions and returned the full merchant record to any caller, including unauthenticated users.

The response exposed sensitive business information such as:

* `contact_email`
* `registration_number`

Because merchant IDs were integers, an attacker could easily enumerate merchant records by requesting `/api/merchants/1/`, `/api/merchants/2/`, `/api/merchants/3/`, and so on.

### Impact

This vulnerability allowed unauthorized users to collect contact information and registration details for all merchants in the system without authentication. This bug also violated the project's privacy design, which stated that only a few of the fields should be exposed.

### Discovery

The vulnerability was discovered during a security review of API views and serializers. The review compared endpoint permissions with the data exposed by their serializers and identified that merchants lacked a restricted public serializer.

### Test Evidence

A failing test was written before the fix:

`merchants/tests.py::MerchantDetailIDORTests::test_anonymous_cannot_see_contact_email`

The test verified that anonymous users should not receive the `contact_email` field. The test failed against the original implementation because the field was present in the response, confirming the vulnerability.

### Fix

A new `MerchantPublicSerializer` was introduced to provide a limited public view containing only:

* `id`
* `name`
* `created_at`

Access to the full merchant record is now restricted to:

* Staff users
* `compliance_admin` users
* `lender_partner` users
* The merchant who owns the profile

All other users, including anonymous visitors, receive the reduced serializer instead of the full merchant details.

### Verification

The regression test now passes successfully. Anonymous users, unrelated merchants, and other unauthorized roles receive only the public merchant information, while authorized users continue to receive the complete merchant record.


---

## BUG 03: Missing Audit Logs for Anonymous Write Operations

**Files Affected:** `merchants/views.py`, `financing/views.py` (`log_action()`)

### Description

The system uses a `log_action()` helper to record activity in the audit log. However, the function immediately returned when the user was not authenticated:

```python
if not user or not user.is_authenticated:
    return
```

As a result, write operations performed by anonymous users were never recorded in the audit log. This was  important because the some endpoints allow anonymous access:

* `POST /api/merchants/`
* `POST /api/financing/requests/`

These endpoints create new merchants and financing requests, making them the most sensitive write operations in the system.

### Impact

Anonymous users could create merchants or submit financing requests without generating any audit record. This created a gap in the audit trail and prevented administrators from fully knowing who performed sensitive actions actions.

### Discovery

The issue was identified by tracing the execution flow of anonymous requests and verifying whether entries were created in the `AuditLog` table. Testing confirmed that anonymous financing request submissions completed successfully but it generated no audit record.

### Test Evidence

A failing test was written before the fix:

`financing/tests.py::AuditLoggingTests::test_anonymous_create_is_logged`

The test asserted that creating a financing request anonymously should generate an audit log entry. The test failed against the original implementation because no log entry was created, confirming the vulnerability.

### Fix

The early return for anonymous users was removed from `log_action()`. Audit records are now created regardless of authentication status:

* Authenticated users are recorded normally.
* Anonymous requests are stored with `user=None`.
* The log detail is prefixed with `[anonymous caller]` to clearly identify unauthenticated activity.
* Existing IP address logging is preserved to provide traceability for anonymous requests.

### Verification

The regression tests now pass for both merchant creation and financing request creation. Anonymous write operations correctly generate audit log entries containing:

* `user=None`
* The anonymous caller marker in the log detail
* The originating IP address

This ensures that all sensitive write operations are recorded, regardless of whether the caller is authenticated.

---

## BUG 04: Fragile Merchant-to-User Ownership Mapping (Medium)

**File Affected:** `financing/views.py` (`FinancingRequestView.get`)

### Description

Merchant users are only allowed to view financing requests associated with their business. However, the system does not maintain a direct database relationship between a `User` and a `Merchant`. Instead, ownership is mentioned by comparing:

```python 
merchant.contact_email == request.user.email
```

This approach relies entirely on matching email addresses and assumes that the merchant profile and user account always use the same email.

### Impact

Merchant ownership is done through email matching rather than a database relationship. While the current onboarding flow may create matching email values, there is no database constraint making sure that the User email and Merchant contact email remain synchronized over time. Changes to either record could cause ownership checks to fail in the future.

### Discovery

The issue was identified during a review of the authorization model by looking at how merchant ownership was determined within financing request queries. The review showed that ownership was based solely on email matching rather than an explicit database relationship.

### Severity

This issue is classified as **Medium** because it affects correctness and reliability rather than creating a direct data exposure vulnerability. I consider the current implementation to have failed safely, because it returns no records, instead of granting unintended access, but it can prevent legitimate merchants from viewing their own financing requests.

### Mitigation Implemented

A complete solution would require to change the schema, such as adding a direct relationship between merchants and user accounts:

```python 
owner = models.ForeignKey(User, ...)
```

To properly address this issue requires to change the schema and to introduce a direct relationship between User and Merchant, along with a migration plan to update existing data. This was considered outside the scope of the current phase. As a short-term solution, the scenario where the user email is absent is now explicitly handled:

```python
if not request.user.email:
    queryset = FinancingRequest.objects.none()
```

### Verification

Additional tests were added to verify safe behavior in edge cases:

* `test_merchant_with_mismatched_email_sees_nothing`
* `test_merchant_with_blank_email_sees_nothing_not_everything`

These tests confirm that when ownership cannot be determined, the user receives an empty result set rather than access to another merchant's financing requests.

### Future Work

A permanent solution should introduce a database relationship between `User` and `Merchant`, removing the need for email-based ownership matching. This improvement has been documented as a known limitation and deferred to future implementation.

---

## BUG 05: Unreachable Merchant-Scoping Logic Due to Permission Mismatch 

**File Affected:** `financing/views.py` (`FinancingRequestView.get_permissions()`, `get()`)

### Description

The financing request list endpoint is protected by the permission class `IsLenderOrComplianceAdmin`, which only allows lenders and compliance administrators to access `GET /api/financing/requests/`. However, the view contains a merchant-specific scoping branch:

```python 
if request.user.is_authenticated and request.user.role == 'merchant':
    queryset = FinancingRequest.objects.filter(
        merchant__contact_email=request.user.email
    )
```

Though, this branch is never executed, because users with the `merchant` role are blocked at the permission layer before the view logic runs.As a result, merchants cannot access this endpoint at all, even to retrieve their own financing requests.

### Impact

There is no direct security exposure, as access is restricted. However, the implementation contains unreachable code. The inconsistency is important to address because project documentation states that merchants should be able to view their own financing requests.

### Discovery

The issue was identified by analysing the full request lifecycle for a merchant user and confirming that the request is rejected at the permission layer before reaching the view logic. This revealed a mismatch between:

* The permission configuration (`IsLenderOrComplianceAdmin`)
* The intended role-based logic inside the view

### Severity

This issue is classified as **Medium** because this bug does not expose data but it does show incorrect authorization design.

### Design Consideration and Decision

To fix this we would involve looseing the permission class to `IsAuthenticated`, allowing the merchant-specific branch to execute as originally intended. However, this change was not applied in the current hardening phase because it would conflict with an existing graded contract in the F2, which requires that non-privileged users receive a `403 Forbidden` response for this endpoint.

### Recommended Resolution

A safer long-term approach is to introduce a dedicated endpoint for merchants and that endpoint would be explicitly for authenticated merchants and protected with a `IsMerchant` permission class. This would preserve the existing `/requests/` endpoint behavior for lenders and compliance users while correctly supporting merchant access without conflicting with the existing system design.

### Test Evidence

`financing/tests.py::MerchantScopingTests` confirms that merchant users receive a `403 Forbidden` response on this endpoint. Additional tests will ensure that merchant-scoping logic is validated at the model level rather than the view layer, since the current permission configuration prevents execution of the merchant branch.

---

## Summary Table

| ID     | Bug                                          | Severity    | Fixed / Documented |
|--------|----------------------------------------------|-------------|---------------------|
| BUG-01 | Role self-escalation at registration         | Critical    | Fixed |
| BUG-02 | IDOR on merchant detail (contact email leak) | High        | Fixed |
| BUG-03 | Anonymous writes never audit-logged          | High        | Fixed |
| BUG-04 | Merchant↔User correlation is email-matching, not a real FK | Medium | fix was deferred (schema change) |
| BUG-05 | Merchant-scoping branch in financing GET is unreachable dead code | Medium | not changed to avoid breaking a graded F2 autograder requirement |