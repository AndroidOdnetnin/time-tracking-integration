# What the demo can change

[Return to the walkthrough](README.md)

This is a single-user local example. The only writable records are fictional Python objects held by [the demo](demo.py). Starting a new server creates a fresh day. **Reset demo** restores the original records for every tab using that instance.

## How a review works

1. [The server](server.py) accepts a small set of commands. For the missing entry, the browser can choose only an ID from the example's destination list. It cannot supply a record body, URL, account or number of hours.
2. [The preview](workbench/daily_preview.py) groups timers by local day, description and project. It keeps exact shares in seconds and rounds the combined hours for a record once. An unresolved entry blocks the entire review.
3. A complete preview gets a random, single-use review ID bound to a fingerprint of the sample day. A new preview replaces the previous one. The ID expires after five minutes. Applying an expired review, an old tab's review or a review made before an outside edit requires another comparison.
4. The server checks the review again and rebuilds the proposed changes from its own records. It stages them on a copy, runs the comparison again and replaces the sample records only if verification succeeds. A failed comparison leaves the original sample untouched.

The command-line example uses a separate text mapping for a team review. Workbench goes a step further and allocates the meeting across distinct review tasks. Both examples account for the same eight hours.

## Local boundaries

The server listens on `127.0.0.1`. It checks the host, browser origin and a per-run request key and serves only the built page and its referenced JavaScript and CSS. The key is available to anyone who can load the page locally. It helps reject unwanted browser requests and does not establish user identity. All tabs on this instance share one fictional day.

Use this on your own machine. Do not expose it through a public tunnel, put real time records in the examples or supply service credentials. The program has no live-account authentication or permission model. Installing dependencies requires access to the package registries. The running example makes no outbound service calls.

A real integration needs account-level permissions, independent verification of each write and recovery for partial failures. The in-memory swap in this example cannot guarantee an all-or-nothing update across two external systems.
