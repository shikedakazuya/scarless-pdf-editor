# Scarless Build Workspace — Development Standard 1.1
Compatible with Scarless Build Manager 0.6.

## Required project layout
One project per ZIP, optionally inside a single enclosing folder. Place these files together at the project root:
- `project.json`: UTF-8 metadata, schema version 1.
- `main.py`: launch the application from source; no packaging or publishing.
- `build_dev.py`: local development package; never sign, notarize or publish.
- `build_app.py`: local distribution package; sign only if explicitly enabled.
- `requirements.txt`: runtime dependencies.
- `requirements-build.txt`: build dependencies (may be empty).
- README.md: setup, output locations, tests, supported OS and known limitations.

## Metadata
Use project.example.json and project.schema.json. Keep name stable across releases and increment version. Default signing and publishing to false. Publishing true expresses intent only, not authorization to upload. Never put credentials in metadata.

## Execution contract
Manager invokes each Python entry using its managed virtual environment, with cwd at project root. Scripts must use sys.executable for Python subprocesses, pathlib for paths, and return nonzero on failure. Do not require interactive terminal input. Print progress to stdout/stderr. Use local dist/ for final artifacts and build/ for intermediate files. Never delete files outside the project. Do not install into global Python or create redundant virtual environments. Declare all dependencies, pin release dependencies where practical. Windows builds run on Windows, macOS builds on macOS.

## Signing and publishing
SCARLESS_SIGNING=1 permits signing for Release Build only, and only if project.json signing is true. Treat missing or other values as disabled. SCARLESS_PUBLISHING=0 is always passed by Manager 0.5. Build scripts must never upload to GitHub, R2 or other external services. For signed releases use platform signing tools, verify signatures and notarization where applicable, fail on signing errors. Never silently substitute unsigned artifacts. Read signing configuration from external environment or OS credential storage. Existing PDF Editor variables: BAYSPAIR_SIGN_CONFIG, SCARLESS_MAC_SIGN_IDENTITY, SCARLESS_NOTARY_PROFILE. Do not include private keys, tokens, .env, certificates with private keys, local databases or customer data in ZIPs or public source bundles. Public source bundles must include corresponding source, build instructions and applicable licenses. Manager 0.5 does not automate publishing; use the integrated Release Manager after reviewing outputs.

## UI and delivery
Prefer Python/PySide6 for cross-platform desktop applications. Use clean cards, readable spacing, meaningful vector pictograms, consistent accent colors, responsive layouts and background workers for long operations. Include automated tests for core behavior. Deliver a source ZIP, excluding .venv, caches, build outputs and secrets. State tests actually executed and unverified platform behavior. Include this standard in future Manager releases and update the schema and prompt together when the contract changes.

## Legacy compatibility
Projects without project.json are treated as legacy. Manager can invoke app.py/main.py and build scripts but cannot guarantee that legacy scripts respect signing or publishing flags. Review them before execution. A build_app.py filename alone never establishes signing intent.

## Manager 0.5 publication
Source publication is a separate explicitly approved operation in GitHub. Use a clean source folder containing the exact corresponding source and license/build instructions. Build scripts still must not publish. R2 cleanup is separate from project builds.

## Manager 0.5.1: GitHub source handoff
Release scripts should produce a versioned `<product>_<version>_Source.zip` under `release-candidate/` (including platform subfolders). The manager selects matching source archives from the active workspace, rejects conflicting archives, and previews a temporary extracted snapshot before explicit publication. Repository mappings are local per project name. Binary output remains separate.

## 1.1 release artifact contract
Release builders should emit release-result.json in the final candidate directory, after successful native checks. Schema version 1 includes project, version, platform, architecture, artifacts mapping role to relative filename and SHA256, and verification flags source/signature/license. Signature flag means native signing checks passed, not merely requested. Manager verifies file hashes. Legacy source discovery supports dist/release-candidate and release-candidate. Public distribution still requires manual corresponding-source and license review. Internal apps default to signing/publishing false.
