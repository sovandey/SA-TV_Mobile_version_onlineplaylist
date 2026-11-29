# SA-TV – Update guide (playlist, app update, broken channel)

Ei guide-e 4 ta jinish ache: (1) ek bar setup, (2) channel add/remove, (3) app update sobar kache pathano, (4) channel kharap hole ki hoy.

---

## 1. Ek bar-er setup (shudhu prothombar)

1. GitHub repository **Public** rakho (nahole app playlist porte parbe na).
   Repo → Settings → General → neeche **Change visibility → Public**.
2. Repo → **Settings → Actions → General → Workflow permissions** → **Read and write permissions** select kore **Save**.
3. Signing key (app update-er jonno must):
   `SA-TV-SECRETS-GITHUB.txt` file-e 2 ta secret ache. Repo → **Settings → Secrets and variables → Actions → New repository secret**
   - `KEYSTORE_PASSWORD`
   - `KEYSTORE_BASE64`
   Ei file **kokhono repo-te upload korbe na**. Backup rakho. Key harale pore ar update install hobe na.
4. Ei zip-er shob file repo-te upload koro (purano file replace).
5. **Actions → SA-TV Android APK Build → Run workflow** (publish tick chhara) → APK banabe → **Artifacts → SA-TV-apk** theke download kore phone-e install koro / bondhuder dao.
   Ei holo tomar **prothom version**. Ekhon theke sobai update pabe.

---

## 2. Channel add / remove – sobai automatic pabe (APK update lagbe na)

File: **`playlist/channels.m3u`**  (GitHub-e file khule ✏️ pencil → edit → **Commit changes**)

Notun channel add:

```
#EXTINF:-1 tvg-logo="https://.../logo.png" group-title="Indian Bengali",Channel Name
https://example.com/live/index.m3u8
```

- `group-title` ei 6 ta-r ekta hote hobe: `Indian Bengali`, `Bangladesh`, `Hindi`, `Sports`, `FM Radio`, `Kids`
- Channel remove: oi 2 line (`#EXTINF...` ar link) delete kore commit.
- Backup link: **same naam-e** aro ekta `#EXTINF` + link niche add koro. Prothom link na chollle app nijei porer link try kore.
- Sports / Kids / Hindi / FM Radio-te app nijeo internet theke kichu channel ane. Tumi chaile specific kono channel hide korte `playlist/config.json`-er `"blocked"` list-e naam likho: `"blocked": ["Channel Name"]`. Shob auto channel bondho korte `"autoSources": false`.

Users-er app jokhon khule (ba ⟳ chape) tokhon notun list pay. Commit korar pore 5 minute-er moddhe (GitHub cache).

---

## 3. App update sobar kache pathano

1. Code change (ba notun file upload) koro.
2. **Actions → SA-TV Android APK Build → Run workflow**
   - **publish** ✔ tick koro
   - **notes** e likho notun ki ache (user-er popup-e dekhabe)
3. 3-5 minute pore: **Releases**-e notun version, ar `playlist/config.json` auto update hoye jabe.
4. Users app khulle popup dekhbe: **"Update available → Update now"**. Button chaple APK download hoy, install korte hoy.

**Zoruri update (force):** `playlist/config.json`-e `"minVersionCode"` ke latest version code-er soman kore dile purano app-e popup bondho kora jay na — update chhara cholbe na.

Note: Android-e "unknown source" install-er permission user ke dite hobe (prothombar).

---

## 4. Channel kharap hole ki hoy (automatic)

**A. App nijei backup link try kore** – channel-er ekadhik link thakle.

**B. Protiti 6 ghonta-y GitHub nijei shob link test kore** (`Check channels` workflow):
- cholche emon link age rakhe
- sob link fail hole public iptv-org list theke same `tvg-id`-r notun link khuje ber kore prothom link banay
- `playlist/STATUS.md`-e dekhay kon channel ekhono kaj korche na
- Tumi manually **Actions → Check channels → Run workflow** chalate paro.

**C. User report korle:** player-e **Report** (ba "Report broken channel") chaple GitHub Issue page khole (title `Broken: Channel Name`). Submit korle workflow auto channel check kore, comment kore, issue close kore.

### Sima (jana dorkar)
- GitHub server USA-te. India/Bangladesh-only channel oikhan theke "dead" dekhte pare, tai amra **kokhono channel auto-delete ba hide kori na** – shudhu STATUS.md-e dekhai. Remove korar siddhanto tomar.
- Report button-e user-er GitHub account lagbe. Account chhara report-er jonno alada server lagbe (Google Form / Telegram bot) – pore korte pari.
- Public repo-te playlist shobai dekhte pabe.

---

## 5. Update option kaj korche ki na – kibhabe check korbe

**Sohoj test (APK banate hobe na):**
1. App-er ekdom niche **"SA-TV v1.0.N (build N) – Check for updates"** ache. Version number header-eo (SA-TV-r niche) dekha jay.
2. GitHub-e `playlist/config.json` kholo, ✏️ edit kore likho:
   `"latestVersionCode": 999, "latestVersionName": "9.9.9", "apkUrl": "https://example.com/test.apk", "notes": "test"`
   → Commit. 5 minute opekkha koro (GitHub cache).
3. App-e **Check for updates** chaplei popup ashbe: **"Update available"**. Test shesh hole config.json ager moto (`1`) kore dao.
4. Update na thakle app likhe dekhay: **"You have the latest version"**.

**Asol test:**
1. Build #N APK install koro (phone-e).
2. Kono ekta choto change kore **Run workflow → publish ✔** chalao (build #N+1 hobe).
3. Purano app (#N) khulo → popup ashbe → **Update now** → APK nambe → install. Install-er por version number #N+1 dekhabe.

---

## 6. Android TV-te install kora

1. TV-r Play Store theke **Downloader** (by AFTVnews) app install koro.
2. TV **Settings → Apps → Security & restrictions → Install unknown apps → Downloader → ON**.
3. Downloader khule URL box-e likho (tomar repo-r nam diye):
   `https://github.com/OWNER/REPO/releases/latest/download/SA-TV.apk`
   → **Go** → download hole **Install**. (Age ekbar **publish ✔** diye release banate hobe.)
   Onno upay: pen drive-e `SA-TV.apk` rekhe TV-r file manager diye install, ba "Send Files to TV" app.
4. SA-TV TV-r app list-e banner soho dekhabe.

**TV remote:**
- **Up** = porer channel, **Down** = ager channel (CH+ / CH- button-o kaj kore)
- **OK** = controls dekhao / play-pause, **Left/Right** = button-e jao, **Back** = bahire
- Home screen-e arrow key diye category ar channel select kore **OK** chaplei chole.

## 7. Notun ja ja ache (ei version)
- Lock screen / screen off holeo **FM radio chole** (notification-e play/pause dekhay). TV channel screen lock-e pause hoy.
- Video **resolution** menu (AUTO, 1080p, 720p…): stream ja ja quality dey shudhu setai dekhabe.
- **Pop-up video (PiP)**: player-er upor-e pop-up button, ba Home chaple video chhoto window-e chole.

## 8. Android TV UI, logo ar stream error (notun)
- TV te ekhon bam dike category menu, dan dike channel grid. D-pad diye ghure OK chaple chole.
- TV te video sobsomoy full screen. Dekhar somoy Up = porer channel, Down = ager channel. OK/Left/Right chaple controls ashe, Back chaple ferot.
- Logo kalo hoto karon launcher icon JPG chhilo. Ekhon PNG icon + TV banner deya hoyeche. Purono app uninstall kore notun APK install koro, na hole TV launcher purono icon cache rakhe.
- "This stream is not available right now" ager moto ar sathe sathe ashbe na: app ekhon 3 bar nijei retry kore, live-window theke pichiye gele live e fire ashe, tarpor backup link try kore, tarpor-i error dekhay. Stream chalu hole error nijei sore jay.
- Tomar playlist (channels.m3u) use kora hoyeche. "indian Bengali" ke "Indian Bengali" kora hoyeche (app ekhon boro/choto hater akhor niye matha ghamay na).

## 9. Version 2 ar update test (notun)
- App ekhon **v2.0.N** (versionCode = 2000 + N). Ager sob build (code < 2000) notun release dekhle update dialog dekhabe.
- Test: (1) Ager Fixed9 build ba onno purano APK phone/TV te thakuk. (2) Actions -> Build -> Run workflow -> publish = true. (3) Purano app khule "Check for updates" chaple (ba restart) update dialog ashbe. Notun APK download kore install korle v2 hoye jabe.
- Notun v2 APK sorasori install korle ar update dekhabe na (karon ota-i latest).
- Logo: adaptive full-bleed icon + Android 12 splash er logo/background fix kora hoyeche.
- TV te Back chaple sorasori channel list e fire jay.

## 10. In-app update + "package conflict" (notun)
- "Update now" chaple ekhon app-er bhetorei APK download hoy (percent dekhay), tarpor installer nijei khule. Browser lage na.
- Prothom bar "Install unknown apps" allow korte bolbe (Android-er niyom, eriye jawa jay na). Allow kore Back chepe abar "Update now" chaao.
- "App not installed as package conflicts" mane: ager app ar notun APK **alada signing key** diye sign kora. Ager build gulo debug key (protibar notun) diye hoyechhilo, ekhon permanent key. Ei **ek bar** purano app uninstall kore notun APK install korte hobe. Tarpor theke sob update thik thak install hobe, karon key ekhon sobsomoy ek.
- Check: Actions log-e "Using your permanent signing key." likha thaka chai. "KEYSTORE_BASE64 secret not set" warning ashle secret set nei, update install hobe na.

## 11. Version 3 (notun)
- App ekhon **v3.0.N** (versionCode = 3000 + N). v2 ba tar age-r app-e update dialog ashbe.
- Video te "SA TV" watermark (chhoto logo + likha) dan upor kone. Controls dekhale lukiye jay, PiP te chhoto hoye thake. Radio te dekhay na.
- Push korar niyom: file replace -> commit -> Actions -> Run workflow -> publish tick, notes e "v3: SA TV watermark".

## 12. Playlist agent (notun)
`Actions -> "Playlist agent (check + auto-update)"` protibar 3 ghontay nijei chale (ba Run workflow diye ekhoni chalao). Kaj:
1. `playlist/channels.m3u` er sob link test kore (HLS manifest + prothom segment).
2. Kono channel er **sob** link fail korle iptv-org index theke (tvg-id, na thakle channel er naam diye) notun link khuje. Prottek candidate **age test hoy**, shudhu je gulo sotti chole segulo-i max 2 ta jora hoy (notun link age, tomar purano link backup hishebe thake).
3. Save er age safety check: kono channel hariyeche ki na, file thik ache ki na. Thik na hole kichu change hoy na.
4. Sob link fail hole (runner block) kichu likhe na. Kono link/channel **delete hoy na** (GitHub server USA te, India-only stream USA theke fail dekhay).
5. `playlist/STATUS.md` te dekhay kon channel ekhono fail. Oi gulo tumi dekhe remove/replace koro.
- Playlist change e notun APK lage na. App khulle/Reload chaple notun playlist ashe.
- Eta AI model noy, ekta automatic script (kono API key/khoroch nei).

## 13. Fixed15 - bug fix release (kono notun feature nei)
- **Playlist agent (`tools/check_channels.py`)**: replacement khujar somoy ekhon shudhu *same language list* e naam match kore. Bengali channel shudhu iptv-org er Bengali list e, Hindi shudhu Hindi list e. "Colors Bangla" ke ar Hindi "Colors" diye replace kora jabe na. FM Radio kokhono touch hoy na. Sports/Kids shudhu `tvg-id` mile replace hoy. Naam theke `bangla`/`tv`/`news` word ar bad dey na, shudhu HD/SD/FHD/UHD bad jay.
- `playlist/STATUS.md` ekhon shudhu tokhon-i change hoy jokhon asol result badle (ager moto prottek 3 ghontay commit hoy na).
- **Version offset**: repo notun account e nile GitHub er run number 1 theke shuru hoy, tokhon versionCode ager theke choto hoye update atke jay. Eta thik korte repo te `Settings -> Secrets and variables -> Actions -> Variables` e `VERSION_OFFSET` naam e ekta variable banao. Value = ager repo te shesh release er run number (ba tar cheye boro). Build number = offset + run number. Variable na dile 0 dhora hoy.
- App: `PlaylistMonitorWorker` (6 ghontay phone e shudhu data nosto korto) ar 3 ta unused class delete hoyeche. Video TextureView leak fix. Phone e hardware Back ar gesture Back ekoi kaj kore. Update link khali thakle toast dekhay.

## 14. Hindi channels add korar tool (Fixed16)
Notun channel list `tools/wanted_hindi.txt` e ache (106 ta naam, ekta line e ekta). Naam bodlate/bariye nite ei file edit koro.
1. Actions -> **"Add wanted channels (tested links only)"** -> Run workflow.
2. Tool iptv-org er Hindi list theke **hubohu same naam** diye channel khuje, prottek link **test kore** (HLS manifest + prothom segment). Shudhu je link chole segulo `playlist/channels.m3u` e `Hindi` group e jora hoy (max 2 ta: prothom link + backup).
3. Je channel playlist e already ache, seta abar add hoy na. Same channel naam + same link duibar thakle ekta rekhe baki ta delete hoy. Tomar onno kono channel delete hoy na.
4. `playlist/ADDED.md` e dekhabe: ki add holo, ki already chilo, ki khuje paoa jay ni, ki link test e fail korlo.
- HD ar non-HD alada. "Aaj Tak HD" er HD link na thakle seta add hoy na (SD link ta "Aaj Tak" e jabe).
- GitHub server USA te, tai India-only link test e fail dekhate pare. Oi channel gulor jonno workflow chalate **include_unverified** tick dao. Tokhon shobcheye bhalo link ta add hobe kintu ADDED.md te "not verified" lekha thakbe, tumi phone/TV te dekhe nio.
- Playlist change e notun APK lage na.

## 15. Fixed17: Hindi channel add bug fix
- Fixed16 e "No link found" asto, karon iptv-org channel er naam `Aaj Tak (1080p) [Not 24/7]` er moto lekha, ar tool `(1080p)` bad dito na. Ekhon `(...)` ar `[...]` ongsho bad diye naam milay (`tools/add_channels.py` ar `tools/check_channels.py` duto-te).
- "X HD" chaile iptv-org er 720p/1080p link o nibe. Plain naam chaile shobcheye bhalo quality age.
- `playlist/ADDED.md` e ekhon "Similar names found in iptv-org" ar "Debug" section ashe. Kono channel na pele eder dekhe `tools/wanted_hindi.txt` e naam thik koro, tarpor abar workflow chalao.
- Shudhu 2 ta file replace korlei hoy: `tools/add_channels.py` ar `tools/check_channels.py`. Notun APK lagbe na.

## 16. Fixed18: extra source list (tools/sources.txt)
- `tools/sources.txt` e jei URL gulo thake, add-channels tool sob gulo te channel khuje. Ekhon ache: `gnaidu05/iptv india-active.m3u` ar `iptv-org index.m3u` (shudhu Indian channel). iptv-org Hindi list ager moto shobar age dekha hoy.
- Notun playlist source jora dite oi file e ekta line e raw `.m3u` URL boshao (`#` diye shuru hole comment). GitHub repo page URL (`github.com/...`) cholbe na, raw `.m3u` file URL lagbe.
- HD ar non-HD alada: "X HD" shudhu asol HD entry (iptv-org e `@HD`) pele add hoy. HD na pele "Similar names" e dekhabe.
- Je entry te alada header/referrer lage (`#EXTVLCOPT` line thake), oigulo bad dewa hoy, karon app oi header pathay na.
- Bengali/Bangladesh er source (`ben.m3u`, BDIX list) Hindi list er jonno na, oi gulo Bengali/Bangladesh channel er jonno pore kaje lagbe.
