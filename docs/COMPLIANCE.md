# EcoTracker: Compliance notes

**Not legal advice.** Written 2026-12-13 for a small portfolio demo. Laws and rules below are from general knowledge, not checked against official text today: verify before relying on them.

## Personal data inventory
| Data | Where | Purpose | Retention |
|---|---|---|---|
| Email address | `auth_user` (Neon) | Login | Until the account is deleted |
| Password (hashed) | `auth_user` | Login | Same |
| Activity records (date, category, quantity, CO2e) | `core_emissionrecord` | The app's function | Same |
| Server logs (IPs, URLs) | Render | Operations | Set by Render (verify) |
| Auth tokens | Browser `localStorage` | Session | Until logout or expiry (access 60 min, refresh 1 day) |

No analytics, no ads, no cookies set by the API, no third-party trackers (verify with a browser network check before release).

## Processors
| Processor | Role | Region |
|---|---|---|
| Render | Hosting API and static site | Singapore for the API; static site on a CDN |
| Neon | Database | Singapore |
| GitHub | Code and CI (no user data) | n/a |

## Consent and notice
- The README says the demo account is public and tells visitors not to enter real data. Whether the Login page repeats this warning in words: verify.
- There is no privacy policy page and no consent checkbox at signup. For a public launch with real users, add a short privacy notice (TODO, owner decision).

## Applicable laws (verify)
- India: the Digital Personal Data Protection Act, 2023 may apply to processing personal data of people in India. Its rules and dates were still being phased in when last known (verify current status). Email and activity data are ordinary personal data.
- If users outside India sign up (for example the EU), GDPR may apply (verify). The demo is meant for reviewers, not for real users.

## Deletion process
There is no self-service delete. The owner can delete a user by exact email in the Django shell or database; related companies and records are removed by CASCADE (uploaded file bytes on disk, if any, are not). Live smoke accounts are deleted the same way by exact username.

## Review triggers
Re-read this file when: the repo or demo is opened to real users; a processor changes; a new data field is added; analytics or email sending is added; the owner moves hosting region.
