# Embody and TD Knowledge MCP

This integration gives an MCP client two coordinated views of FlexGPU:

- the TD Knowledge MCP supplies grounded TouchDesigner/StreamDiffusion
  documentation and the checked-in FlexGPU project contract;
- Embody Envoy supplies live operators, parameters, errors, performance, TOP
  captures, undoable mutations, and multi-session coordination.

The project contract is
`integrations/embody/flexgpu-project-context.json`. It contains only public,
stable paths and operating rules. It deliberately excludes credentials,
private component internals, absolute machine paths, runtime data, and model
material.

## One-time local setup

1. Work on an ignored copy such as
   `projects/FlexShow-moge2-embody-local.toe`.
2. Drop the current `Embody-v6.0.131.tox` into that local project.
3. Set Embody's AI Project Root to a custom ignored folder such as
   `runtime/embody-ai`. This keeps Embody's generated AI configuration away
   from the public repository root.
4. Enable Envoy on `127.0.0.1`. Port `9870` is the initial fallback; Embody
   may advance to another local port during a rapid restart.
5. Leave Embody/TDN externalization off. The private StreamDiffusionTD
   component and working pipeline must not be exported automatically.
6. Save as a new ignored working TOE only after the live project is healthy.
   TouchDesigner's versioned-save option may create a `.1.toe` successor.
7. Only if `.codex/config.toml` is missing, copy `.codex/config.toml.example`
   to that ignored path. Otherwise update the existing TD Knowledge table in
   place. Replace every placeholder with an absolute local path.
   Keep [optional Codex defaults](../README.md#optional-codex-defaults-for-development)
   above all tables; they are not server arguments. Set
   `TD_KNOWLEDGE_MCP_PYTHON` to the `td-knowledge-mcp` project's own
   `.venv/Scripts/python.exe`, not the `td-ai-assistant` library interpreter;
   those environments can have different dependencies. Keep the `--envoy-config` argument pointed at
   `runtime/embody-ai/.embody/envoy.json` and `--project-context` pointed at
   `integrations/embody/flexgpu-project-context.json`.
8. Restart the MCP client so it loads the project-scoped server configuration.

The local `.codex/config.toml` is ignored because it contains machine-specific
absolute paths. It launches the sibling `td-knowledge-mcp`, points it at the
sibling knowledge index, and supplies the checked-in FlexGPU project context.
The server follows the active instance in the Envoy registry instead of
assuming that fallback port `9870` remained available. It then verifies
`/project1/flexgpu` before exposing live tools. This keeps FlexGPU isolated
when another TouchDesigner project is open. Do not configure a second direct
Envoy server unless intentionally debugging the proxy.

## Connection check

Validate the checked-in contract and local wiring from the repository root:

```powershell
.\scripts\Test-TDKnowledgeBridge.ps1
.\scripts\Test-TDKnowledgeBridge.ps1 -RequireEnvoy -WaitReadyMs 30000
```

The first command validates local paths, probes the configured Python/server
pair with `--help`, and reports whether the registered Envoy instance is ready.
The CLI probe is bounded to 10 seconds by default (`-RuntimeTimeoutMs`), does
not install dependencies, and discards stdout/stderr so local diagnostics are
not published. `python_runtime=ready` means the CLI loaded successfully, not
that an MCP session or generated-image pipeline has been validated.
The second command makes the live TouchDesigner process and
its loopback listener mandatory and follows registry changes for up to 30
seconds, which covers a normal cold-start registration window. Neither command
starts or changes TouchDesigner, and neither publishes local paths.

If a previous TouchDesigner process ended without unregistering and Embody
reports that ports 9870-9879 are occupied, use:

```powershell
.\scripts\Repair-FlexShowEnvoyRegistry.ps1
.\scripts\Repair-FlexShowEnvoyRegistry.ps1 -Repair
```

The first command is a dry-run. The second creates a timestamped backup and
atomically prunes only entries that do not have both a live TouchDesigner PID
and a matching loopback listener. It never kills TouchDesigner and it is
restricted to this checkout's ignored runtime registry. Also close the
TouchDesigner Textport after diagnostics; while it is open, the timeline can be
paused and live Envoy calls that require cooking may time out.
If TouchDesigner is minimized and its cook loop has stopped, restore the
existing window before retrying. Do not close an unsaved review session just
to recover the bridge.

If the registry and interpreter are correct but Envoy is still offline, confirm
that Embody's **Envoy Enable** is on and the timeline can advance during
startup. A combined-podcast TOE saved with its public **Play** control off can
re-pause the timeline. For a deliberate check, first mute public **Audio
Enabled**, then enable **Play**; restore both previous settings after the test.
These checks do not require changing private component internals, tool
permissions, or externalization settings. Do not save over the working TOE as
part of a connectivity probe.

For a checkpoint with a reviewed, filename-scoped Envoy startup callback,
carry the scope forward only in the new machine-tagged copy. Verify a fresh
TouchDesigner process can open that exact file and register its own loopback
listener while playback remains paused. A listener from the prior process is
not proof of startup. Keep the previous TOE and the project-local preferences
separate from shared MCP configuration.

With TouchDesigner closed, the MCP should still expose:

- `get_td_project_context`
- `query_td_knowledge`
- `search_td_docs`
- `get_knowledge_stats`

With the local FlexGPU TOE open and Envoy enabled, the same server should also
expose Envoy tools such as `get_td_info`, `query_network`, `get_op_errors`,
`capture_top`, and `get_project_performance`.

The PowerShell preflight validates the configured CLI runtime, configuration,
registry following, process identity, and TCP reachability. The MCP tool checks above remain the
end-to-end proof that the knowledge library and live Envoy proxy negotiated
successfully.

For the first live audit:

1. Read the complete project context.
2. Confirm `get_td_info` reports TouchDesigner 2025.32820.
3. Discover `/` and verify `/project1/flexgpu`.
4. Check recursive errors before making changes.
5. Capture the source color, completed color, position, installation, and all
   wrap/artistic surface outputs.
6. Confirm visual perspective as well as the automated pixel-quality verdict.
7. Read project performance only after outputs are visually correct.

## Safety

Envoy must remain bound to `127.0.0.1`. Do not externalize or inspect the
private `StreamDiffusionTD.tox`; use its public TOP boundary. Do not allow
clear-first imports, destructive deletes, forced quits, or project saves
without explicit approval. The public-sync gate remains authoritative for
GitHub publication.
