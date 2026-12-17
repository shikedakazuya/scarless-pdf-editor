# Windows installer and Authenticode signing

## Build without signing (internal test)

Install NSIS 3.x once in Windows Terminal:

```
winget install -e --id NSIS.NSIS
```

Run `Build_Windows_Dev.bat` for unsigned internal testing. `Build_Windows.bat` requires signing. It finds NSIS via PATH, the standard Program Files paths or `BAYSPAIR_MAKENSIS`. GUI tests remain mandatory. Setup.exe, Portable.zip and app source are generated in the version-specific `release-candidate` directory. Installer and uninstaller need native Windows testing. The source archive is not a completed corresponding-source distribution.

## Azure Artifact Signing (formerly Trusted Signing)

Use a paid Azure subscription, create an Artifact Signing account, complete organization Public identity validation for the legal entity, and create a Public Trust certificate profile. Assign the Artifact Signing Certificate Profile Signer role to the signing account. Follow Microsoft's current setup and integration instructions:

- https://learn.microsoft.com/en-us/azure/artifact-signing/quickstart
- https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-signing-integrations

Install the compatible SignTool and Artifact Signing client/dlib, then prepare Microsoft's metadata.json outside this project. Set up authentication (e.g. Azure CLI or workload identity; follow the provider instructions). The dlib architecture must match SignTool. Use the provider's RFC 3161 timestamp service.

## Required release signing configuration (also supports traditional OV certificates)

Save a JSON file outside this source folder, preferably `%USERPROFILE%\ScarlessSigning\windows-sign.json` (automatically detected), or set BAYSPAIR_SIGN_CONFIG to an alternate path. The two arrays are command arguments, not shell scripts. The builder appends the absolute filename to both commands. Replace all illustrative paths, thumbprints and timestamp server as appropriate.

Azure example (PowerShell/Terminal: adjust paths for your installation):

```json
{
  "sign": ["C:\\Signing\\signtool.exe", "sign", "/v", "/fd", "SHA256", "/tr", "http://timestamp.acs.microsoft.com", "/td", "SHA256", "/dlib", "C:\\Signing\\Azure.CodeSigning.Dlib.dll", "/dmdf", "C:\\Signing\\metadata.json"],
  "verify": ["C:\\Signing\\signtool.exe", "verify", "/pa", "/v", "/tw"]
}
```

OV certificate available through the Windows certificate store / hardware token (example for Sectigo; use actual CA timestamp server and certificate thumbprint):

```json
{
  "sign": ["C:\\Signing\\signtool.exe", "sign", "/sha1", "CERTIFICATE_THUMBPRINT", "/fd", "SHA256", "/tr", "http://timestamp.sectigo.com", "/td", "SHA256"],
  "verify": ["C:\\Signing\\signtool.exe", "verify", "/pa", "/v", "/tw"]
}
```

Open Command Prompt in the project folder, then:

```bat
set "BAYSPAIR_SIGN_CONFIG=C:\Signing\bayspair-sign.json"
Build_Windows.bat
```

Or in PowerShell:

```powershell
$env:BAYSPAIR_SIGN_CONFIG = 'C:\Signing\bayspair-sign.json'
.\Build_Windows.bat
```

The updater EXE is signed before bundling. The app EXE is signed and verified before packaging, the NSIS-generated uninstaller is signed and verified at compile time (`!uninstfinalize`), and Setup.exe is signed and verified after compilation. The portable ZIP contains the signed app EXE. Third-party libraries are not re-signed by this hook. Signing errors stop the build, and the incomplete Setup.exe is removed. Signatures and verification need real Windows testing; no certificate or signing credentials are included. Signed status does not guarantee absence of SmartScreen warnings. The Mac release build uses Developer ID signing and Apple notarization; see MAC_BUILD_GUIDE.md.
