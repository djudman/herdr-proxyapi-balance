# ProxyAPI Balance

A compact, theme-aware row that shows the ProxyAPI account balance in the Herdr sidebar. It sits below the agent list and above the “This computer” footer.

![ProxyAPI balance row in a Herdr sidebar](preview.png)

## What you see

A 42 px row inherits the sidebar background. It shows the ProxyAPI label, the current balance in rubles, and three icons: a plus in a circle (top up the balance, opens https://console.proxyapi.ru/billing), a bar chart (usage statistics, opens https://console.proxyapi.ru/usage), and a refresh icon. The refresh icon changes to an ellipsis while loading and an exclamation mark after an error. Links open in the system default browser.

## How it behaves

The refresh icon requests the balance immediately. Changes to any Herdr agent status also trigger a refresh. A background refresh runs once a minute, whether an agent is working, blocked, done, or idle.

Herdr does not expose a signal for each individual model request. The mod works across Codex, Claude, Qwen, and other agents that report status to Herdr.

## Built from

The view is main.js, mounted as a block in a personal layout. Place the block after sidebar-lists and before sidebar-footer. The mod uses Herdr’s agents(), exec(), checking(), theme(), and window() APIs, plus a GET request to the ProxyAPI balance endpoint.

install.py installs the mod on Windows, macOS, and Linux using only Python’s standard library. It clones the active layout when the balance block is not already in the sidebar.

The API key comes from PROXYAPI_API_KEY in the Herdr process environment. On Windows, the mod also checks the current User environment scope through PowerShell. The key is held in memory only.

## Watch out

Set PROXYAPI_API_KEY before using the mod. The ProxyAPI key must be allowed to read the balance endpoint. Herdr’s per-request model usage events are not available, so the mod refreshes on agent status changes and once a minute in the background.

The installer requires a running Herdr window and Python 3. The preview uses a sample balance.

## Done when

- herdr-app check passes for the installed mod folder.
- The balance row appears below Agents and above This computer.
- The amount is shown in rubles and the refresh icon updates it.
- The plus icon opens the billing page and the bar chart opens usage statistics.
- install.py completes on Windows, macOS, and Linux.