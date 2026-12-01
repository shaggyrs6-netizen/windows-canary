# Windows Canary

![Windows Canary beta with the yellow radar canary](artwork/windows-canary-beta-2-thumbnail.png)

**[Download the Windows 11 x64 beta](https://github.com/shaggyrs6-netizen/windows-canary/releases/tag/v0.1.0-beta.2)** · [Five-minute test guide](TESTING.md)

**Looking for physical Windows 11 x64 laptops and desktops.** Canary has been tested in a Windows 11 Pro VM. We especially need someone to put a laptop to sleep, wake it, and check that the bird is still in the tray, feed checks resume and the same incident does not trigger a second alert. Please report bugs and successful hardware tests by **opening a pull request** with a short written report. [How to send a test report](TESTING.md#report-your-results-in-a-pull-request)

Windows Canary uses the Omarchy Canary v0.4.1 country directory, official feeds and incident lifecycle. Open the tray panel to check eligible feeds or use **Check now**. Use **Directory** to select a country, search provider aliases, add favourites and choose alerts. Link-only rows open the provider's own outage or support page. The main panel retains starred and subscribed services across country changes.

The bird shows the state of alert-enabled services: yellow for no selection, green for current clear status, orange for one affected service, red for multiple affected services and purple for unavailable status. A purple dot marks cached incidents awaiting confirmation. Freshness expires after 15 minutes. Five-minute background checks are on by default while Canary is running, including when the panel is closed. You can turn them off in Settings. Canary remembers your choice after restart and upgrade. Desktop alerts are still enabled per service. Settings also include connection probes, quiet hours and one-hour snooze. **Test alerts** uses independent sample data.

## Install on Windows 11 x64

Run `Windows-Canary-0.1.0-beta.2-Setup-x64.exe` and open **Windows Canary** from Start. The per-user installer includes the runtime. Launching it from Start again opens the existing panel. Quit from the tray before upgrading or uninstalling. To remove the app, use Windows **Settings → Apps → Installed apps**. Preferences survive reinstalls. In **Settings**, choose **Check for updates** to compare your installed version with published releases, including betas. If a newer version is available, **View release on GitHub** opens its release notes and downloads.

![Checking for releases in Windows Canary Settings](screenshots/beta-2-update-settings.png)

[Update available](screenshots/beta-2-update-available.png) · [Up to date after installing beta.2](screenshots/beta-2-up-to-date.png)

## Choose a country or add a service

Open **Directory → Country**, type the country name and press Enter, or pick it from the list. Search by provider name or alias. Choose **Add custom service**, enter its name, then its public status-page URL. Canary adds it to favourites. Recognised feeds offer alerts. Other pages open as provider links.

![Searching for BT in the UK directory](screenshots/country-search.png)

## Run from source

Run with Python 3.12 and the pinned Qt bindings from this folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\pythonw canary.py
```

Enable incident alerts and choose **Replay sample incident** twice. Only the first transition sends an incident notification. **Reset sample** returns to baseline. Escape or the window close button hides the panel. The tray menu offers Open, Send test notification and Quit. Windows may place the bird under the taskbar overflow arrow.

Preferences are saved per user under the app's local data directory, in `prototype/preferences.ini`. Each launch starts the synthetic incident at baseline. The installer registers Windows Canary as the notification sender. Supported incident notifications include an **Open status page** button. A prompt in the panel lets you turn on background checks when you subscribe to alerts.

![Windows Canary test notification](screenshots/windows-notification.png)

## Build the installer

With Python 3.11+ and NSIS 3 on a Linux build host, run `python packaging/build.py dist/Windows-Canary-0.1.0-beta.2-Setup-x64.exe`. The builder checks each pinned x64 runtime download against its SHA-256 digest. It generates a per-user offline installer and uninstaller. See [screenshots](screenshots/) for the Windows VM captures.

The catalogue, parsing and incident rules and tray bird geometry are adapted from the v0.4.1 MIT source. The Netherlands directory includes contributions by @tolixx. The canary artwork comes from Lee Shand's MIT-licensed Omarchy Canary. See LICENSE.
