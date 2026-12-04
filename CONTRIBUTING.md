# Contribution guide

Use topic branches, synthetic fixtures and scoped pull requests. Keep REST request validation close to routes and scoring algorithms independently testable. Changes to storage need an Alembic revision and a clean-database migration check. Preserve student ownership and deterministic score provenance. Include tests when a change affects permissions, ranking, weighting, deadlines or runner behavior.

Follow the commands in docs/TESTING_GUIDE.md before submitting. Describe the flow tested and any credential-dependent check left unverified. Use lockfiles for dependency changes. Never include real student data or provider credentials in a fixture.
