## ADDED Requirements

### Requirement: Certificate check of the ECB rate fetch
The system SHALL fetch the ECB reference rates over HTTPS with the certifi CA
bundle. It SHALL NOT use the CA bundle of the operating system for this fetch.
The fetch SHALL check the certificate of the ECB site.

#### Scenario: The system bundle does not hold the root of the ECB site
- **WHEN** the CA bundle of the operating system does not hold the root
  certificate of the ECB site, and the certifi bundle holds it
- **THEN** the fetch of the rates succeeds, and the import converts the amounts
  to the euro

#### Scenario: The certificate of the site is not valid
- **WHEN** the certificate of the site does not chain to a root in the certifi
  bundle
- **THEN** the fetch fails, and the import refuses the file and tells the user
  that the ECB rates are not available
