# Code Signing Policy

This document describes the code signing policy for **Moltskin Browser** (`https://github.com/yushui2022/Moltskin-Browser`).

## Windows Code Signing (SignPath Foundation)

Free Windows Authenticode code signing is provided by [SignPath.io](https://signpath.io/), with certificates issued by the [SignPath Foundation](https://signpath.org/).

> **Publisher Identity Notice**: Windows installers and launchers signed through SignPath Foundation display **SignPath Foundation** as the verified publisher in Windows SmartScreen and Authenticode signature dialogs.

### Scope of Signed Artifacts
- Only binaries compiled directly from this public repository's source code via trusted CI workflows (such as the native Windows launcher `Moltskin.exe` built from `release/windows/launcher.cpp` and release installers built from `release/windows/MoltskinSetup.iss`) are submitted for signing.
- Unrelated third-party executables are never submitted for signing under this policy.

### Team Roles & Access Controls
- **Committers & Reviewers**: Project maintainers with write access to `yushui2022/Moltskin-Browser`. External pull requests require maintainer review before merging to `main`.
- **Approvers**: Designated project maintainers authorized to inspect release artifacts and explicitly approve signing requests in SignPath.
- **Multi-Factor Authentication (MFA)**: All committers, reviewers, and approvers are required to enforce MFA on both their GitHub accounts and their SignPath accounts.

### Build Provenance & Release Approval
- Artifacts submitted to SignPath are built from tagged commits on `main` via reproducible GitHub Actions workflows, never from ad-hoc local developer builds.
- Every release signing request requires explicit manual approval in SignPath prior to HSM signing, and published releases include `SHA256SUMS.txt` checksums for independent verification.

### Privacy & Telemetry
- Moltskin is a local-first, open-source (MIT) application with zero cloud telemetry or user tracking.
- No personal data or credentials are transmitted to SignPath during the signing process.

## macOS Code Signing
- macOS Apple Silicon `.dmg` releases are signed with an Apple Developer ID Application certificate and notarized via Apple's Notary Service (`spctl --assess` verified).
