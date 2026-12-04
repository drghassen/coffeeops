# Public jury demonstration access

The credentials on this page are temporary, publicly shared application demonstration credentials authorized by the project owner for Nuit de l'Info 2026 jury evaluation. They must not be reused for any production system. Local and AWS credentials are independent.

This page publishes application credentials only. It does not contain AWS IAM credentials, AWS access keys, SSH private keys or TLS private keys.

## Local environment

### CoffeeOps

- URL: [http://localhost:5174](http://localhost:5174)
- Authentication: Operator Token
- Operator Token: `a51fae4debf31cdc751ff72a4c0219a683abe182b04f246934b4c21b2a9a2a94`

To authenticate:

1. Open the CoffeeOps URL.
2. Paste the operator token into the login form.
3. Submit the form to open the Operations Console.

`START.ps1` sets `COFFEEOPS_TOKEN_FILE` to `%LOCALAPPDATA%\CoffeeOps\development\operator.token`. If the file does not exist, the script generates a random token; if it exists, the value is preserved. `compose.api.yaml` mounts the file as the `COFFEEOPS_API_TOKEN` Compose secret. An independently initialized workstation can therefore have a different effective token from the published local demonstration token.

### Grafana

- URL: [http://localhost:3000](http://localhost:3000)
- Username: `admin`
- Password: `b58f0d5616974900a95dc3717fb5a7de5ce228cdbc4e446294f7e05e5f2efbdd`

To authenticate:

1. Open the local Grafana URL.
2. Enter `admin` as the username.
3. Enter the local demonstration password shown above.
4. Select **Log in**.

`START.ps1` generates `GRAFANA_ADMIN_PASSWORD` in the local `.env` only when `.env` is absent. An existing Grafana volume can retain credentials initialized during an earlier run, so the effective password may differ on another workstation.

### Explorer Sentinel

- [Field Explorer](http://localhost:5173/explorer)
- [Star Command](http://localhost:5173/command)
- [Simulation Lab](http://localhost:5173/simulator)
- Authentication: None in the local environment

Open any interface directly in the browser. No login form or HTTP authentication is required locally.

## AWS EC2 — live demonstration

### CoffeeOps Operations Console

- URL: [https://108.130.15.69/](https://108.130.15.69/)
- Authentication: Operator Token
- Operator Token: `23c86c30656a2935a36d43bab2e2dc24f3c6b736160f3641268f51d3f46922fe`

To authenticate:

1. Open the public CoffeeOps URL and confirm the HTTPS connection.
2. Paste the AWS operator token into the login form.
3. Submit the form to open the Operations Console.

### Grafana Observability Platform

- URL: [https://108.130.15.69/grafana/](https://108.130.15.69/grafana/)
- Username: `admin`
- Password: `4e44d9d16720add6b19ddd730d834827a7db638cfd220f7f40437eb3ce071b07`

To authenticate:

1. Open the public Grafana URL and confirm the HTTPS connection.
2. Enter `admin` as the username.
3. Enter the AWS demonstration password shown above.
4. Select **Log in**.

### Explorer Sentinel — main application

- Base URL: [https://108.130.15.69:8443/](https://108.130.15.69:8443/)
- Authentication: HTTP Basic Authentication
- Username: `jury`
- Password: `1234`

Available interfaces:

- [Field Explorer](https://108.130.15.69:8443/explorer)
- [Star Command](https://108.130.15.69:8443/command)
- [Simulation Lab](https://108.130.15.69:8443/simulator)

To authenticate:

1. Open the base URL or one of the interface URLs.
2. When the browser displays the HTTP Basic Authentication prompt, enter `jury` as the username.
3. Enter `1234` as the password.
4. Submit the browser prompt to continue to Explorer Sentinel.

The supplied URLs and credentials are owner-authorized demonstration data. The public HTTPS authentication boundaries were validated with the documented AWS credentials. An exhaustive interactive browser walkthrough was not run during the final release pass.

## Public credential risks and required cleanup

Publishing these credentials means anyone who can reach the endpoints can attempt to use them:

- the CoffeeOps operator token permits access to operational data and incident status actions;
- the public Grafana `admin` account has administrative privileges, increasing the impact of unauthorized access;
- the Sentinel password `1234` is weak and vulnerable to guessing or automated brute-force attempts;
- HTTP Basic credentials are reusable on every request and rely on TLS to protect them in transit;
- repository history can retain credentials even after the current file is changed.

Immediately after jury evaluation:

1. Remove or restrict public access to the demonstration endpoints, including TCP 8443.
2. Rotate the AWS CoffeeOps operator token.
3. Rotate the AWS Grafana administrator password and review administrator access.
4. Replace or remove the Sentinel Basic Authentication account and weak password.
5. Review access logs for unexpected use.
6. Invalidate any local demonstration credential that was reused elsewhere.

See [AWS deployment](AWS_DEPLOYMENT.md) and [security posture](SECURITY.md) for network, TLS and residual-risk details.
