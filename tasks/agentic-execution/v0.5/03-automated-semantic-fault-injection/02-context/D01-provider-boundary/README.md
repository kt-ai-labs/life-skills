# D01 - Provider Boundary

## Question and Scope

Which minimal HTTP policy supports the actual authorized evaluation configuration
without weakening non-local transport or other validation? Read-only, no inference,
provider request or implementation.

## Findings and Proposal

The actual selected configuration was inspected with `tomllib`, retaining only
allowed provider fields privately. Calling the current canonical configuration
loader reproduced the HTTPS-only rejection. Actual values and source are retained
in [private observation](../../private-evidence/execution-workspaces/D01/provider-observation.md).
The neighboring evaluation worktree is clean and was not modified or launched.

Implement one shared URL validation path in `evalkit/config.py` for direct and
selected imports. Proposed secure rule:

- HTTPS remains required for every non-local host.
- HTTP permits exact case-normalized `localhost`, or a strict `ipaddress` literal
  classified loopback: IPv4 `127.0.0.0/8` and IPv6 `::1`.
- No DNS-resolved generic hostname allowance, suffix match, private-network rule,
  compatibility mode or switch. Reject trailing-dot/encoded/alternate localhost
  forms, ambiguous numeric shorthand, mapped IPv6 and scoped address spellings.
- Preserve provider fields/types, nonnegative retry values, `responses` wire API,
  credential mode, catalog and all unrelated configuration validation. Reject
  userinfo including empty forms, query/fragment, missing/ambiguous authority and
  invalid/out-of-range ports without leaking configured values in errors.

The localhost rule trusts its standard local-name semantics; URL classification
does not certify resolver, proxy or server behavior, pin a socket destination or
prove reachability. This is a bounded local transport rule, not transport security
against malicious local runtime configuration. The underlying native-client
transport behavior is not changed.

## Deterministic Test Matrix

Run every transport case through direct and imported selected settings. Positive:
existing HTTPS destinations and case handling; exact localhost with/without valid
port/path; multiple strict IPv4 loopback literals; bracketed IPv6 loopback. Negative:
ordinary/public, RFC1918, link-local, unspecified and non-loopback IPv6 HTTP;
misleading localhost suffixes, trailing dot, encoded/whitespace/backslash authorities,
numeric shorthand and mapped/scoped IPv6; credentials including empty userinfo,
query/fragment, malformed brackets, ports and unsupported schemes. Preserve complete
existing setting-type/retry/wire-api/no-endpoint/import-selection regressions.
Replace superseded blanket-local-HTTP rejection assertions, not preserve a legacy
mode. Update `INFRASTRUCTURE.md` and focused test documentation consistently.

## Primary Evidence and Limitations

[Configuration](../../../../../../plugins/general/agentic-execution/evals/evalkit/config.py),
`_codex_import` and `validate`;
[transport tests](../../../../../../plugins/general/agentic-execution/evals/tests/test_provider_transport.py);
[security documentation](../../../../../../plugins/general/agentic-execution/evals/INFRASTRUCTURE.md),
Optional provider and file authentication. These sources were read at baseline
`d44a1c30475d112080214dd79984431fdc96cc86`. Current reproduction is a configuration
failure, not fixed behavior. No security regression suite or provider request ran.
RT001 remains applicable; implementation and independent regression are execution.

## Outcome

D01 complete: actual cause and a concrete narrow policy/test matrix are established
for definition. No essential provider-shape unknown remains.
