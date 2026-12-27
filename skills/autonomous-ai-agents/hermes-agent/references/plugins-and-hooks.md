# Hermes plugins, hooks, and their lifecycle

Everything an agent needs to write a Hermes plugin, make a change take effect in a **live** gateway, or
remove a plugin without leaving debris.

## Layout and registration

```
~/.hermes/plugins/<name>/plugin.yaml   # name, version, description, provides_hooks: [...]
~/.hermes/plugins/<name>/__init__.py   # def register(ctx): ctx.register_hook("<hook>", fn)
```

Enabled plugins live in `config.yaml → plugins.enabled` (a bare name is the plugin dir name).
The authoritative hook-name list is `hermes_cli/plugins.py` — currently `pre_tool_call`,
`post_tool_call`, `transform_terminal_output`, `transform_tool_result`, `transform_llm_output`,
`pre_gateway_dispatch`, `on_session_end`.

`reload-plugins` re-reads `__init__.py` in place (see below), so a hook can be iterated without
restarting Hermes.

## `transform_tool_result` contract

```python
def _on_transform_tool_result(tool_name="", args=None, result=None, session_id=None, **_):
    ...
    return new_result_or_None   # None = leave the result untouched
```

- Return a **string** to replace the result, `None` to pass it through. Fail open: wrap in
  try/except and return `None` on any error, timeout or missing dependency.
- Skip your own tools/prefixes in the filter, or the hook recurses on itself.
- **`os.getcwd()` in a hook is the gateway's install root**, shared by every session
  (`hermes_cli/plugin_session.py` says so at the top). For the session's working directory use
  `hermes_cli.plugin_session.session_cwd()`; for the directory an MCP child would resolve use
  `agent.runtime_cwd.resolve_context_cwd()`. A plugin that files state under the wrong cwd
  writes it where the paired MCP tool will never look.
- Only *some* tools route through this hook. `terminal` results are truncated by Hermes itself
  (head+tail plus a saved `cache/terminal-output/*.log`), so a hook sees little value there.
  Verify per tool by running a >threshold result and looking at what came back, instead of
  assuming the hook covers everything.

## Making a change take effect in the live gateway

| Changed | How to apply |
|---|---|
| Plugin/hook code (`__init__.py`) | control-socket verb `reload-plugins` (below), or a new session |
| `mcp_servers` entry | user-issued slash command `/reload-mcp` (re-reads config, respawns children) |
| Anything else in `config.yaml` | `/restart` (drains and restarts the gateway); CLI: exit and relaunch |

`reload-plugins` from a script (it is the same verb the dashboard uses):

```python
import sys; sys.path.insert(0, "<hermes-agent source dir>")
from gateway.control_socket import query_gateway_control
from hermes_constants import get_hermes_home
ans = query_gateway_control(get_hermes_home(), "reload-plugins", timeout=30.0)
# ans['plugins'] -> loaded plugin list; ans['activations'] -> per-plugin hooks/commands now active,
# e.g. {'key': 'context-mode', 'activated_now': {'gateway_transforms': ['transform_tool_result']}}
```

The activation entry is the proof the hook is live; its absence from `ans['plugins']` is the
proof it is gone. Run it with a Python that can import the Hermes source tree.

A **running** MCP stdio child keeps the argv it was spawned with — editing `mcp_servers.args` in
config and then reconnecting is not enough, only `/reload-mcp` respawns it. Tool names from a
removed server stay in the current session's toolset until then.

## Editing Hermes config from the agent

`patch` / `write_file` against `$HERMES_HOME/config.yaml` is refused by design ("Refusing to write to
Hermes config file … Agent cannot modify security-sensitive configuration"), matching the
"never hand-edit config.yaml" invariant. Use the CLI verbs instead:

```bash
hermes config set <section.key> <value>
hermes plugins list | enable <name> | disable <name> | remove <name>
hermes mcp list | test <name> | remove <name>
```

`hermes plugins remove` deletes the plugin directory **and** the `plugins.enabled` entry;
`hermes mcp remove` deletes the `mcp_servers` block and its OAuth tokens. Both are non-interactive
when they get a name argument. Prove the result by parsing the file
(`<venv>/bin/python -c "import yaml; yaml.safe_load(open('…/config.yaml'))"`) plus
`hermes plugins list` / `hermes mcp list`.

## Removing a hand-wired plugin completely

When the user says "remove X and all its traces", the config entry is the smallest part:

1. `hermes plugins remove <name>` and, if it registered one, `hermes mcp remove <name>`.
2. Kill the orphaned MCP child (`ps -eo pid,args | grep <pkg>`); it outlives the config entry.
3. `npm uninstall -g <pkg>` (or `pip uninstall`) — the module tree and the bin shim go with it.
4. Delete the plugin's own state/index/cache directory (`~/.<plugin>/`, project databases).
5. `skill_manage(action="delete")` on the skill that documents it, then strip its lines from
   `skills/.curator_ledger.jsonl` (backup first; filter the JSONL by `"skill": "<name>"`).
6. Remove the memory entry that describes the wiring.
7. Remove backups and scratch probes you created while installing/testing it.
8. Verify: `reload-plugins` answer has no such plugin, config parses, `hermes mcp list` is clean,
   `~/.<plugin>` is gone, no process left, and a big tool result now comes back **raw** again
   (for a `transform_tool_result` hook this is the real functional check).

Not removed by any of the above: the package tarball in `~/.npm/_cacache` (shared cache — offer
`npm cache clean --force`, do not force it), and the text of past chat messages/session logs.

## Probing an MCP/stdio server without the gateway

To reproduce what a live session sees, speak JSON-RPC to the server directly over stdio:
spawn it with the gateway's own args, send `initialize`, then `notifications/initialized`, then
`tools/list` / `tools/call`, and read stdout until the response carries the matching `id`. Run the
probe from the **same cwd** the gateway would use — `agent.runtime_cwd.resolve_context_cwd()`, or
read `/proc/<pid>/cwd` of the live child. A cwd/scope mismatch between two halves of one feature
is invisible in both of them and shows up only when you compare them.

A stdio child's cwd is `mcp_servers.<name>.cwd` when set, else
`agent.runtime_cwd.resolve_context_cwd()` (`tools/mcp_tool_transport.py::_stdio_launch`), and it is
fixed for the connection's lifetime.
