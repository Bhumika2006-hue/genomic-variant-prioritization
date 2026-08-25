# Availability monitoring

Locus checks the public workspace page and the protected service health endpoint twice per hour. A successful check requires an HTTP 200 response from the public page and a `ready` response from the protected service.

If a check fails, the repository opens one issue labeled `locus-availability` and appends subsequent failed checks to that same issue. Once a later check succeeds, the issue receives a recovery note and closes automatically. This keeps the project owner informed without exposing credentials or user records.

The monitor evaluates service availability only. It does not submit cases, analyses, contact requests, or any patient information.
