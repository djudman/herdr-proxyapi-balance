# ProxyAPI Balance for Herdr

A compact, theme-aware balance row for the Herdr sidebar. It appears below the agent list and above the “This computer” footer.

![ProxyAPI balance row in a Herdr sidebar](preview.png)

## Quick install

Requires Python 3 and a running Herdr window. The installer uses only the Python standard library.

- Windows: run py -3 install.py
- macOS and Linux: run python3 install.py

It copies the mod, checks it with Herdr, clones the active layout to a personal layout when needed, and places the row under the agent list. It leaves the original layout intact. If the mod is already installed with different files, add --force to replace them.

## API key

Set PROXYAPI_API_KEY in the environment available to Herdr. The installer never reads or writes the key.

- Windows: the mod checks the Herdr process environment, then the current User environment scope.
- macOS and Linux: export the variable in the shell or login session that launches Herdr.

If you change the variable after Herdr is already running, restart Herdr so the process inherits it. The plugin keeps the key in memory only.

## Requirements

- Herdr with mod support, running while the installer runs.
- Python 3.
- A ProxyAPI API key allowed to read the account balance.
- Network access from Herdr to https://api.proxyapi.ru/proxyapi/balance.

Set HERDR_APP_HOME or pass --app-home if Herdr uses a non-default app folder. Set HERDR_APP_EXECUTABLE or pass --herdr-app if the Herdr CLI is not on PATH.

## Manual layout placement

If you prefer to install the mod files yourself, add a 42 px block to a personal layout after sidebar-lists and before sidebar-footer:

~~~json
{
  "id": "proxyapi-balance-sidebar",
  "type": "block",
  "size": { "px": 42 },
  "content": { "mod": "proxyapi-balance" }
}
~~~

Then run herdr-app check against the installed mod folder.

The row has three icons on the right (lucide SVGs, tinted by the theme): a
plus in a circle opens the ProxyAPI billing page
(`https://console.proxyapi.ru/billing`) to top up the balance, a bar chart
opens the usage statistics page (`https://console.proxyapi.ru/usage`), and
the refresh icon triggers a manual update. The row shows an ellipsis while
loading and an exclamation mark after an error. Links open in the system
default browser.

## Refresh behavior

Herdr exposes agent status changes, but not a signal for every individual model request. The mod refreshes immediately when an agent status changes and otherwise polls once a minute, whether agents are working or idle. This works across agents that report status to Herdr, including Codex, Claude, and Qwen.