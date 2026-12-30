# Security and release review

Use fictional data. The Flask application remains a local prototype. Reports and policy excerpts can be personal or commercially sensitive even without employee IDs. Limit access, encrypt storage, delete working copies and output files on schedule, and never attach a real export, credential, descriptor, image or policy to an issue or PR.

## Boundaries

- Store independent random session and demo secrets outside Git. Replace the demo database for isolated development. A password change in the environment does not change an initialized account. Do not reuse seed accounts with real data.
- Session, CSRF and role checks protect the app. Parameterized ORM filters scope rows before projection. API logs contain endpoint and status only. Keep debug disabled. Configure trusted proxies, TLS, secure cookies, rate limits, monitoring and access review before any connected use. Protect web-server access logs against query-string disclosure.
- Never expose the demo port publicly. No liveness checks or encryption of stored face descriptors exist. Native matching remains optional and unsuitable for consequential decisions. Do not process real staff biometrics without appropriate authority, security controls, alternatives and deletion procedures.
- File analysis is local, bounded and read-only. Use reviewed exports, CPU and memory limits and a private directory. Workbook formulas and error cells are rejected. Use least-privileged OS accounts. Prevent concurrent untrusted changes to granted roots, which could race file checks. Only grant MCP dedicated directories, never symlinks or shared writable directories.
- No remote model API is configured. The dashboard's general chat calls local Ollama and should only use an offline model with cloud features disabled and restricted egress. Disable external tracing. Treat all text as untrusted and review citations. The agent client may transmit prompts or tool output independently. Use only an approved client. Never permit documents to select tools or issue commands.
- If a secret or private file leaks, restrict access, revoke credentials, follow incident procedures and coordinate any history remediation with the owner. Report privately via GitHub Security Advisories if enabled or an established private maintainer channel.

## Dependency review

CI checks the resolved default dashboard, MCP, skill and test environment. Optional dlib and learned embedding stacks need separate audits before use. Pillow 13.0.0 fixes the earlier scan findings except [CVE-2026-137940](https://advisories.gitlab.io/pypi/pillow/CVE-2026-137940/). The remaining advisory concerns ImageMath arithmetic. FaceVault decodes images, transposes EXIF orientation and converts to RGB. It never evaluates ImageMath expressions. The CI exception for that single ID expires on 2027-02-01 UTC or earlier if Python source references ImageMath. Review all indirect uses and remove the exception when a fixed release is available. Run `pip-audit -r requirements-test.txt` to see the unfiltered result.

## Ownership gate

No repository license was present in the audited snapshot. Public visibility does not establish redistribution rights. Verify ownership of historical code, dashboard designs, learning notes, brand, sample policies and any internship-derived work with the original rights holders. Do not publish an archive or sell the skill before written clearance and a license decision. Review model, training-data and dependency terms separately. Neither packaging nor CI submits to a marketplace. The archive uses an explicit allowlist of newly added text files and excludes the legacy application, databases, photos, policy corpus, credentials, models and virtual environments.
