import { View, div, svg } from "gpui-kit";
import { h_flex } from "gpui-base";
import { agents, checking, exec, theme, window } from "herdr";

const BALANCE_URL = "https://api.proxyapi.ru/proxyapi/balance";
const TOPUP_URL = "https://console.proxyapi.ru/billing";
const USAGE_URL = "https://console.proxyapi.ru/usage";
const API_KEY_ENV = "PROXYAPI_API_KEY";
const IDLE_REFRESH_MS = 60_000;
const WINDOWS_USER_KEY_COMMAND =
  "[Environment]::GetEnvironmentVariable('PROXYAPI_API_KEY', 'User')";

async function readApiKey() {
  const processKey = String(process.env?.[API_KEY_ENV] ?? "").trim();
  if (processKey) return processKey;

  if (window()?.platform === "windows") {
    try {
      const result = await exec(
        "powershell.exe",
        ["-NoProfile", "-NonInteractive", "-Command", WINDOWS_USER_KEY_COMMAND],
        { timeout: 5_000 }
      );
      const userKey = String(result.stdout ?? "").trim();
      if (result.code === 0 && userKey) return userKey;
    } catch {
      // Fall through to the common environment-variable error below.
    }
  }

  throw new Error(
    "Set PROXYAPI_API_KEY in Herdr's environment. On macOS and Linux, launch Herdr from an environment that has the variable."
  );
}

function readBalance(payload) {
  const candidates = [
    payload?.balance,
    payload?.balance_rub,
    payload?.balanceRub,
    payload?.data?.balance,
    payload?.data?.balance_rub,
    payload?.result?.balance
  ];

  for (const value of candidates) {
    if (typeof value === "number" && Number.isFinite(value)) return value;
    if (typeof value !== "string") continue;

    const normalized = value.trim().replace(/\s/g, "").replace(",", ".");
    if (!/^-?\d+(?:\.\d+)?$/.test(normalized)) continue;

    const parsed = Number(normalized);
    if (Number.isFinite(parsed)) return parsed;
  }
  return null;
}

function formatBalance(value) {
  const parts = Number(value).toFixed(2).split(".");
  parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  return parts[0] + "," + parts[1] + " \u20BD";
}

function iconPath(name) {
  return `mods/proxyapi-balance/${name}.svg`;
}

async function openExternal(url) {
  const platform = window()?.platform;
  if (platform === "windows") {
    await exec("cmd.exe", ["/c", "start", "", url]);
  } else if (platform === "macos") {
    await exec("open", [url]);
  } else if (platform === "linux") {
    await exec("xdg-open", [url]);
  }
}

function readAgentState() {
  try {
    const current = agents();
    const signature = current
      .map((agent) =>
        String(agent.terminal) + ":" +
        String(agent.status) + ":" +
        String(agent.changed_at ?? "")
      )
      .sort()
      .join("|");

    return {
      signature,
      working: current.some((agent) => agent.status === "working")
    };
  } catch {
    return { signature: "", working: false };
  }
}

export default class ProxyApiBalance extends View {
  init(_props, cx) {
    this.apiKey = "";
    this.loading = false;
    this.queuedRefresh = false;
    this.balance = null;
    this.error = "";
    this.lastRefreshAt = 0;

    if (checking()) return;

    const initialState = readAgentState();
    this.agentSignature = initialState.signature;

    this.refresh(cx, true);
    cx.timer.every(1_000, (cx) => {
      if (!window()?.visible) return;

      const nextState = readAgentState();
      const changed = nextState.signature !== this.agentSignature;
      this.agentSignature = nextState.signature;

      if (changed || Date.now() - this.lastRefreshAt >= IDLE_REFRESH_MS) {
        this.refresh(cx, true);
      }
    });
  }

  close() {
    this.apiKey = "";
  }

  refresh(cx, quiet = false) {
    if (this.loading) {
      this.queuedRefresh = true;
      return;
    }

    this.loading = true;
    this.lastRefreshAt = Date.now();
    if (!quiet) this.error = "";
    cx.notify();

    cx.spawn(async (cx) => {
      try {
        if (!this.apiKey) this.apiKey = await readApiKey();

        const response = await fetch(BALANCE_URL, {
          method: "GET",
          headers: {
            Authorization: "Bearer " + this.apiKey,
            Accept: "application/json"
          }
        });

        if (response.status === 401) {
          throw new Error("ProxyAPI rejected the API key.");
        }
        if (response.status === 403) {
          throw new Error("The ProxyAPI key cannot read the account balance.");
        }
        if (!response.ok) {
          throw new Error("ProxyAPI returned HTTP " + response.status + ".");
        }

        const balance = readBalance(await response.json());
        if (balance === null) {
          throw new Error("ProxyAPI returned no numeric balance field.");
        }

        this.balance = balance;
        this.error = "";
      } catch (error) {
        this.error = String(error?.message ?? error);
      } finally {
        this.loading = false;
        cx.notify();

        if (this.queuedRefresh) {
          this.queuedRefresh = false;
          this.refresh(cx, true);
        }
      }
    });
  }

  render() {
    const t = theme();
    const amount = this.balance === null
      ? "\u2014"
      : formatBalance(this.balance);
    const action = this.loading
      ? "\u2026"
      : this.error
        ? "!"
        : "\u21BB";

    return h_flex()
      .id("proxyapi-balance-status")
      .w_full()
      .h(40)
      .px(10)
      .items_center()
      .justify_between()
      .text_color(t.foreground)
      .child(
        h_flex()
          .items_center()
          .child(div().text_size(11).font_medium().child("ProxyAPI"))
          .child(div().ml(8).text_size(13).font_semibold().child(amount))
      )
      .child(
        h_flex()
          .items_center()
          .child(
            div()
              .px(4)
              .text_size(13)
              .text_color(t.dim)
              .cursor_pointer()
              .hover((style) => style.opacity(0.75).text_color(t.foreground))
              .tooltip("Пополнить баланс ProxyAPI")
              .on_click(() => { openExternal(TOPUP_URL).catch(() => {}); })
              .child(svg(iconPath("topup")).size(14))
          )
          .child(
            div()
              .px(4)
              .text_size(13)
              .text_color(t.dim)
              .cursor_pointer()
              .hover((style) => style.opacity(0.75).text_color(t.foreground))
              .tooltip("Статистика использования ProxyAPI")
              .on_click(() => { openExternal(USAGE_URL).catch(() => {}); })
              .child(svg(iconPath("chart-column")).size(14))
          )
          .child(
            div()
              .px(4)
              .text_size(13)
              .text_color(this.error ? t.working : t.dim)
              .cursor_pointer()
              .hover((style) => style.opacity(0.75).text_color(t.foreground))
              .tooltip("Обновить баланс ProxyAPI")
              .on_click((_event, cx) => this.refresh(cx))
              .child(
                this.loading || this.error
                  ? action
                  : svg(iconPath("refresh-cw")).size(14)
              )
          )
      );
  }
}