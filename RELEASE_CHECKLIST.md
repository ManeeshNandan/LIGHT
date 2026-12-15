# LIGHT release candidate checklist

## Verified on v0.24
- [x] SQLite and PostgreSQL CI
- [x] Two concurrent PostgreSQL writers, one stale revision rejected
- [x] 10,000 synthetic ticket benchmark executed (timings in workflow artifact)
- [x] Desktop and mobile Chromium lifecycle tests
- [x] Dependency audit
- [x] GitHub Pages deployment

## Verified on v0.26
- [x] Database CI and aging/SLA aggregation regression checks
- [x] Account throttle regression test (v0.25 PostgreSQL CI)
- [x] Synthetic PostgreSQL backup and restore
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

## v0.27 gates
- [x] Verify v0.27 CI on exact candidate commit
- [x] Operational health endpoint permission regression tests passed on v0.27
- [ ] Physical mobile acceptance and screenshot review
- [ ] Approve version tag and release

## 1.0.0-rc.1
- [x] Verify all workflows on RC1 commit
- [x] Operational dashboard permission and no-cache tests passed in RC1
- [ ] Approve stable release after acceptance

## 1.0.0 release build
- [x] RC1 five workflows successful
- [ ] Exact 1.0 commit CI and Pages deployment successful
- [ ] Create v1.0.0 Git tag and publish release notes after verification
- [ ] Environment-specific production acceptance (see above)

## v1.8 qualification
- [x] All five v1.7 workflows passed on 11fb4ad162e86750f40d24c596f5dd9d91ea4468
- [ ] Exact v1.8 commit database, recovery, browser and dependency checks
- [ ] Inspect dashboard and analytics benchmark results
- [ ] Physical browser and real Django UI acceptance for v1.1–v1.7 features
- [ ] Production SMTP, business SLA policies, authentication, representative load and VAPT
- [ ] Publish release tag after acceptance

## v1.9
- [x] v1.8 all five workflows passed; PostgreSQL 40 tests
- [x] Inspect v1.8 dashboard and analytics benchmark
- [ ] Verify v1.9 static and Django browser workflows
- [ ] Inspect screenshot artifacts and complete production acceptance
