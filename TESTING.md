# Testing Windows Canary 0.1.0-beta.2

This unsigned beta is for Windows 11 x64. Compare the installer's SHA-256 with the release's `SHA256SUMS` before running it. Windows may show an unknown-publisher warning. The installer runs per user.

## Five-minute first run

1. Open Windows Canary from Start. In **Settings**, confirm the version is **0.1.0-beta.2** and choose **Check for updates**. Expect “You’re up to date” while this beta is current. A newer version offers **View release on GitHub**. Background checks run every five minutes by default while Canary is running. You can switch them off here.
2. Open **Directory**, type or select your country, search for a provider and choose **Add favourite**. For a provider of your own, choose **Add custom service** and enter its name and public status-page URL.
3. Choose **Enable alerts** on an official feed. Provider links without feeds open their own outage or support pages. The first successful check establishes a quiet baseline.
4. In **Test alerts**, send a test notification. Look for **Windows Canary** as the sender and try **Open status page**. This uses a sample incident.
5. Close the panel, wait five minutes and reopen it from Start. Check the last check time, your favourite and the single bird in the tray or overflow menu.

## Physical Windows hardware test

We need tests on Windows 11 x64 installed directly on a laptop or desktop. A VM has already covered the installer, live feeds, tray, notifications and hibernation. On a physical PC, please check the installer, tray overflow, notification and settings after relaunch. Ordinary laptop standby is the main gap.

If your Windows laptop supports standby, note the last check time, close the lid or choose Sleep, then wake it. Open Canary, check that the time advances and watch for duplicate alerts about the same incident. Tell us how long it slept and whether you used Sleep or Hibernate. The VM passed hibernation. Native standby still needs a hardware test.

## Report your results in a pull request

Please report issues and successful tests by opening a **pull request (PR)**. All we need is a short text file. You can do this in your browser.

1. Open the [test report template](https://github.com/shaggyrs6-netizen/windows-canary/blob/main/test-reports/TEMPLATE.md) and copy its contents.
2. Select [Add a test report](https://github.com/shaggyrs6-netizen/windows-canary/new/main/test-reports). Sign in to GitHub and fork the repository if prompted.
3. Name the file something unique, such as `beta1-laptop-sleep-yourhandle.md`. Paste the template and fill in the Canary version, Windows build, steps, expected result and actual result.
4. Choose **Commit changes**, commit to a new branch in your fork, then choose **Propose changes** or **Compare & pull request**. Set the base to `shaggyrs6-netizen/windows-canary:main` and select **Create pull request**.

For tray or notification problems, mention whether background checks and alerts for that service were enabled. Reports are public. Crop screenshots to the app or notification.
