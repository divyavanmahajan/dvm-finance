## ADDED Requirements

### Requirement: Log entry for a failed ECB rate fetch
When a fetch of the ECB reference rates fails, the system SHALL write a log
entry with the address, the kind of failure, and the error text. The kind
SHALL be `certificate`, `network`, or `other`.

#### Scenario: The certificate check fails
- **WHEN** the fetch fails because the system cannot check the certificate of
  the ECB site
- **THEN** the system writes a log entry with the kind `certificate`

#### Scenario: The connection fails
- **WHEN** the fetch has a timeout, a refused connection, or a failed name
  lookup
- **THEN** the system writes a log entry with the kind `network`

#### Scenario: The feed is not valid
- **WHEN** the system gets an answer but cannot read it as the ECB feed
- **THEN** the system writes a log entry with the kind `other`

#### Scenario: The PayPal parser has no rate
- **WHEN** a fetch fails during the import of a PayPal file
- **THEN** the system writes the log entry, and the PayPal parser stores the
  native currency as it does now

### Requirement: Second attempt after a network failure
After a `network` failure, the system SHALL try the fetch one more time. It
SHALL NOT try again after a `certificate` or an `other` failure.

#### Scenario: The network fails one time
- **WHEN** the first fetch has a timeout, and the second fetch succeeds
- **THEN** the import converts the amounts to the euro

#### Scenario: The certificate check fails
- **WHEN** the first fetch has a `certificate` failure
- **THEN** the system does not try the fetch again

### Requirement: Refusal message that names the failure
When the SEB or the First Tech parser refuses a file because it has no rates,
the message SHALL tell the user that the ECB rates are not available and
SHALL name the kind of the failure.

#### Scenario: The refusal follows a certificate failure
- **WHEN** the parser refuses the file after a `certificate` failure
- **THEN** the message tells the user that the certificate check failed, and to
  update the app and try again later

#### Scenario: The refusal follows a network failure
- **WHEN** the parser refuses the file after two `network` failures
- **THEN** the message tells the user that the app cannot connect to the ECB
  site, and to examine the internet connection and try again later

#### Scenario: The refusal follows an other failure
- **WHEN** the parser refuses the file after an `other` failure
- **THEN** the message is the current message, which tells the user to try
  again later
