# Azure deployment

Follow the [operator guide and Bicep parameter contract](../infra/azure/README.md). The manual Azure workflow authenticates with GitHub OIDC. Configure a protected GitHub Environment named azure-production, approve its reviewers, restrict its branch and bind the federated identity to its environment subject. Define AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_SUBSCRIPTION_ID and AZURE_RESOURCE_GROUP as repository/environment variables. Add a secret named AZURE_PARAMETERS_JSON with an ARM parameters document containing resource identifiers, image references and Key Vault secret URLs.

Use Azure Container Apps revision health and replica logs to diagnose failures. Check the revision's image digest, database connectivity, extension allowlist, identity permissions and Key Vault resolution before retrying. Monitor aggregate errors and readiness probes. Use a new revision to roll back an image only when its database schema is compatible. Restore a backup separately for migration recovery.

## Free App Service trial deployment

The App Service variant runs the Next.js standalone server on port 8000 and FastAPI on loopback port 8001 in a single Linux F1 Python 3.12 app. It uses a B1ms PostgreSQL Flexible Server with 32 GB storage, and a private Blob container. Keep the trial spending limit enabled. F1 has a daily CPU quota and the app can take time to start after inactivity.

1. Build the web app with the locked npm dependencies, `CONTAINER_BUILD=true` and `API_URL=http://127.0.0.1:8001`. Download Linux x86-64 CPython 3.12 wheels for the API lock file including greenlet, and the npm node-linux-x64 runtime archive matching the build's Node version.
2. Run `python infra/azure/appservice/package.py apps/web/.next WHEEL_DIRECTORY NODE_ARCHIVE interviewiq.zip`. Upload the ZIP through App Service ZIP deployment with remote build disabled.
3. Enable HTTPS and the app's system-assigned managed identity. Grant that identity Storage Blob Data Contributor on the private resumes container. Allow the app's current and possible outbound IPs in the database firewall and allowlist VECTOR in the azure.extensions server parameter.
4. Set APP_ENV to production, APP_ORIGIN to the public HTTPS origin, STORAGE_BACKEND to azure, AZURE_STORAGE_ACCOUNT_URL to the blob endpoint and AZURE_STORAGE_CONTAINER to the container name. Set DATABASE_URL to a postgresql+psycopg URL for the application login with sslmode=verify-full and sslrootcert=/etc/ssl/certs/ca-certificates.crt.
5. For initial setup only, set IQ_BOOTSTRAP_PASSWORD to the password for the database administrator named iqowner. Set the startup command to `bash /home/site/wwwroot/start.sh`. The script creates the database and limited application login, enables vector, then applies migrations. Remove IQ_BOOTSTRAP_PASSWORD once setup succeeds. Check /api/v1/ready again after the restart.
6. Register a temporary student account and verify a resume upload, interview, and report download. Delete the test account afterward. Export any data you need before the trial expires.

## Gemini practice demo

The public exercise at `/practice/python-grid` includes the reviewed question, reference answer and criteria. The feedback endpoint requires a signed-in account, an invitation bound to its email, and confirmation that the tester is an adult in India and is submitting only fictional practice material. Eligibility is self-declared. Only the standalone exercise and submitted answer go to Gemini. The application returns the local self-review when Gemini is unavailable.

Set GEMINI_API_KEY and a random GEMINI_INVITE_SECRET in the API host's environment. The repository secret of the same API key name is used separately by the manual draft workflow. To issue an invitation, run `python scripts/gemini_invite.py .data/tester-invitation.txt` from the operator machine. Enter the invited email and signing secret when prompted. Share the output file privately with that tester. Rotating the signing secret invalidates all prior invitations.
