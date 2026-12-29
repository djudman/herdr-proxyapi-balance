# ProxyAPI Balance for Herdr

A compact, theme-aware balance row for the Herdr sidebar. Place it below the agent list and above the “This computer” footer.

![ProxyAPI balance row in a Herdr sidebar](preview.png)

## Requirements

- Herdr with mod support.
- A ProxyAPI API key allowed to read the account balance.
- Network access from Herdr to https://api.proxyapi.ru/proxyapi/balance.

The mod reads PROXYAPI_API_KEY from the Herdr process environment. On Windows it also checks the current user environment scope through PowerShell. The key is kept in memory only and is never written to a file or included in error messages.

## Install

1. Copy this folder to the Herdr mods directory as proxyapi-balance.
2. Set PROXYAPI_API_KEY in the environment Herdr inherits. On Windows, the mod also reads the User environment scope.
3. Add a 42 px block to a personal layout after sidebar-lists and before sidebar-footer:

~~~json
{
  "id": "proxyapi-balance-sidebar",
  "type": "block",
  "size": { "px": 42 },
  "content": { "mod": "proxyapi-balance" }
}
~~~

4. Run herdr-app check against the installed mod folder.

The refresh icon triggers a manual update. The row shows an ellipsis while loading and an exclamation mark after an error.

## Refresh behavior

Herdr exposes agent status changes, but not a signal for every individual model request. The mod refreshes immediately when an agent status changes and otherwise polls once a minute, whether agents are working or idle. This works across agents that report status to Herdr, including Codex, Claude, and Qwen.