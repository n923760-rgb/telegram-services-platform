# Security Policy

## Supported versions

The current `main` branch is the only supported version. Older branches and
deployments may not receive security fixes.

## Reporting a vulnerability

Please do **not** open a public issue for security problems.

Use GitHub's private vulnerability reporting feature on this repository:

1. Open the repository's **Security** tab.
2. Select **Report a vulnerability**.
3. Include the affected route or file, reproduction steps, impact, and any
   proof of concept that does not expose real customer data or credentials.

If private reporting is not available in your view, contact the repository
owner privately through GitHub and wait for a secure channel.

## Scope

This repository is a development project; do not test against production data,
live accounts, or third-party services. Use synthetic data and a local or
disposable environment.

Especially important areas:

- Telegram bot and Mini App authentication;
- SAR credit accounting and Stars payment handling;
- order persistence, workers and administrative controls;
- database migrations, deployment configuration and secrets;
- accidental exposure of customer data, bot tokens or payment secrets.

We welcome good-faith reports and will allow a reasonable opportunity to fix
the issue before public disclosure.
