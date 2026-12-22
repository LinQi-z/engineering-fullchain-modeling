# Engineering apps

One table shows whether each of the six engineering apps on this machine is installed and running: Fusion, SOLIDWORKS, Bambu Studio, LCEDA, VS Code, and Huorong. Fusion also has a reverse channel so DSH can read the active document, export models, read and write parameters, measure, and take screenshots.

## Usage

1. Settings → **Engineering apps** for the live table; it refreshes every 5 seconds.
2. Call `shopfloor_status` in a session for the same data, including each row's evidence and raw enum values.
3. For the Fusion tools: run `shopfloor_install_addon`, then in Fusion open Utilities ▸ Scripts and Add-Ins ▸ Add-Ins and press **Run** once for `ShopFloor` (a newly installed add-in does not start by itself). `fusion_status` works after that.

## Limitations

- **"Unknown" is not "not running".** The OS may deny process enumeration; the state column then shows "Unknown" and the page says why.
- **Only Fusion has a bridge.** The other five apps report status only and show no online/offline badge.
- **LCEDA's install location is unconfirmed**, so its install column reads "Install unknown".
- **Fusion needs its GUI running**; there is no headless mode. Fusion occasionally hangs on this machine, and after a restart the add-in must be confirmed again.
- **The channel is a file mailbox inside the deployment work directory**, not an HTTP loopback; exports and screenshots land on disk before a path is returned.
- Paths are limited by the `allowedRoots` allow-list; anything outside returns `E_PATH_ESCAPE`.
- `/api/shopfloor/status` is a local read-only status endpoint with no credentials, but it is not behind the page's login, so any local process can read it.
