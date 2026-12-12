
## The gate before push and deploy
Before any session pushes or deploys, check:
1. The `origin..HEAD` commit list: secrets or personal data added or removed; files that must not go public (credentials, personal or legal files, `.claude` settings); no co-author, vendor or model credit lines.
2. The build output: no secret or admin key, no test switches or test sign-in service, no source maps unless intended, no private comments or local paths.
3. Accounts releases: row-level security on, only the public key in the client, delete-account scoped to the caller, redirect URLs limited to the real domain.
4. Dependencies: high and critical audit findings in what ships.
5. Headers on the live or preview site: CSP, HSTS, framing, content type.
Answer **GO**, **GO with notes** or **NO-GO** with reasons and exact fixes. A NO-GO blocks until fixed or until the owner overrides it in their own words.

## How to report a secret
Masked only: type, first 4 characters, length, file:line, commit, date. Never ask anyone to paste a key. Credential files: check only where they are, whether git ignores them, and whether any commit ever held them (`git log --all -- <path>`), never their content.
