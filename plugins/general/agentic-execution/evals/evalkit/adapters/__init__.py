"""Runtime adapters: everything that starts, configures or talks to a specific client process.

Implemented (Codex only):

* ``codex_config.render_client_config`` -> isolated client configuration text (hashed at preparation)
* ``codex_appserver`` -> stdio transport, gated live session recording into the common trial layout
  (``protocol-input.jsonl``, ``protocol-output.jsonl``, ``thread-start.json``, ``effective-config.json``),
  explicit credential copy/removal, live authorization gate
* ``codex_cli`` -> command builder for the preserved focused CLI route

``prepare.py`` and ``live.py`` import these directly because Codex is the only route. The analyzers encode the
Codex native-session/App Server schema; a second harness would add its own adapter *and* schema mapping.
No Claude Code integration is implemented or claimed.
"""
ADAPTERS = ("codex",)
