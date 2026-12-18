# Sandbox write acceptance: synthetic OSF Open test paper

This test is sandbox-only, never production. The owner explicitly authorized publishing this one synthetic fixture on the Zenodo test server. No real research or private content.

1. Register/sign in separately at https://sandbox.zenodo.org/. Open https://sandbox.zenodo.org/account/settings/applications/ and create a **sandbox** personal access token with deposit:write and deposit:actions. Do not put it in Git, chat, shell history, logs or URLs.
2. From this directory run `python3 -m unittest -v test_sandbox_deposit` (7/7 offline tests passed on Python 3.12.16, isolated Linux, Dec 18 2026).
3. Run `python3 sandbox_deposit.py --publish-sandbox-test`. Supply the sandbox token when prompted invisibly, or inject ZENODO_SANDBOX_TOKEN through an existing approved secret mechanism. It creates a uniquely checkpointed draft, uploads a clearly labeled one-page PDF, verifies metadata/MD5 and size, publishes, retrieves the public record without token, verifies test DOI and emits the URL. No retries of ambiguous writes. If any step fails, inspect the receipt and sandbox account; resume only the exact verified numeric ID with `--resume ID --publish-sandbox-test`. If create outcome is unknown, reconcile before starting again.
4. The public receipt must say public_verified and include a 10.5072 test DOI and sandbox.zenodo.org/records/ ID. Open that URL, verify visible title and download/read the PDF. No claim of browser or API live success until both pass.

No token was configured in the isolated environment. Fixture tests are not live publication. No official Zenodo/OSF add-on acceptance or production integration implied. See https://developers.zenodo.org/ for sandbox documentation.
