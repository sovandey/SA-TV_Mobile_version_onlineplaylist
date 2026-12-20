# Sony Sports link sync integration

Copy `tools/sync_sony.py` and `.github/workflows/sync-sony.yml` into the SA-TV repository that contains `playlist/channels.m3u`.

The workflow runs every 30 minutes and can also be started manually from GitHub Actions. It reads `sportlive18/nnn-pro/main/sony.m3u`, looks for current signed URLs matching the 11 Sony Sports channel names, and updates matching entries in `playlist/channels.m3u`. Missing signed source URLs are left unchanged.

The repository must allow GitHub Actions to write contents. The workflow only updates the playlist file; it does not build or publish an APK.
