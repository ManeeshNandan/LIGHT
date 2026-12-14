# LIGHT release candidate checklist

## Verified on v0.24
- [x] SQLite and PostgreSQL CI
- [x] Two concurrent PostgreSQL writers, one stale revision rejected
- [x] 10,000 synthetic ticket benchmark executed (timings in workflow artifact)
- [x] Desktop and mobile Chromium lifecycle tests
- [x] Dependency audit
- [x] GitHub Pages deployment

## v0.26 gates
- [ ] Database CI and aging/SLA aggregation regression checks
- [x] Account throttle regression test (v0.25 PostgreSQL CI)
- [ ] Synthetic PostgreSQL backup and restore
- [x] Browser tests and dependency audit (v0.25)
- [x] Inspect v0.25 benchmark measurements (128.1–156.9 ms, 28 queries)
- [ ] Compare against v0.24 timing baseline (not yet extracted)
- [ ] Review actual screenshots and publish approved images

## Production acceptance (environment-specific)
- [ ] Corporate authentication and account provisioning
- [ ] SMTP delivery and operational alert monitoring
- [ ] HTTPS, Redis, trusted proxy and admin access controls
- [ ] Representative concurrent load test
- [ ] Protected backup restoration rehearsal
- [ ] Physical mobile and accessibility verification
- [ ] VAPT and sign-off

Do not represent a passed CI workflow as production certification.
