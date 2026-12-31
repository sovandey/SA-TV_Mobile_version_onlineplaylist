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

## 17. Fixed19: auto list er naam clean
- App er auto channel list (Sports/Kids/Hindi, iptv-org) er naam theke `(1080p)` / `[Not 24/7]` bad jay. Tai tumi `playlist/channels.m3u` e "Aaj Tak" add korle auto list er "Aaj Tak (1080p)" ar alada hoye duplicate hoy na, tomar ta-i thake.
- Eta app code, tai notun APK build + publish lagbe.
- Playlist ba channel add korte ager moto notun APK lagbe na.

## 18. Fixed20: AdMob banner (test ad)
- Portrait player screen er ekdom niche 320x50 AdMob banner. Android TV, full screen, PiP e dekhay na.
- Default e Google er **TEST ad id** use hoy (kono asol taka ashe na, kono risk nei). Eta notun APK build + publish korle kaj kore.
- Nijer AdMob id: admob.google.com e account -> app add koro -> Banner ad unit banao. Tarpor GitHub repo te Settings -> Secrets and variables -> Actions -> **Variables** e duto variable banao: `ADMOB_APP_ID` (ca-app-pub-xxxx~yyyy) ar `ADMOB_BANNER_ID` (ca-app-pub-xxxx/yyyy). Notun build e real ad ashbe.
- Ad bondho korte (notun APK chhara): `playlist/config.json` e `"adsEnabled": false`.
- Nijer live ad e kokhono click korba na (account ban hote pare). Test korte test id i rakho.
- Upload korar somoy `playlist/` folder replace koro na, nahole tomar `channels.m3u` (add kora channel) ar `config.json` (update version) purano zip er version diye overwrite hoye jabe.

## 19. Fixed21: shobai ek version, Yes/No report, Kids ar FM add
### A. Shobai ekoi version (force update)
- Actions -> SA-TV Android APK Build -> Run workflow -> **publish** tick, **force_update** tick (default tick thake), notes likho.
- force_update on thakle `playlist/config.json` e `minVersionCode` = notun version hoy. Tokhon purano app khulle update popup ashe ar **Later chaapa jay na**, update na korle app cholbe na. Mane shobai ekoi version e ashe.
- Prothombar notun repo theke release dewar age: repo Variables e `VERSION_OFFSET` = **100** dao (Settings -> Secrets and variables -> Actions -> Variables). Nahole versionCode purano app er cheye choto hote pare ar update install hoy na.
- Je purano APK onno repo theke build kora, se oi purano repo er `playlist/config.json` dekhe. Oi purano repo te `config.json` e `latestVersionCode` boro koro (jemon 9999), `minVersionCode` o same, ar `apkUrl` notun repo er release er link (`https://github.com/OWNER/NOTUN-REPO/releases/download/vX/SA-TV.apk`) koro. Tahole purano app o notun APK pabe (signing key same thakte hobe).
### B. "Is this channel working? Yes / No" report
- Player e "Is this channel working? Tell us" chaple GitHub khole na. Ekta popup ashe: **Yes, working / No, not working**. Uttor background e tomar Google Form e jay.
- Setup (ekbar): 1) forms.google.com e notun form banao, 3 ta "Short answer" proshno rakho (Channel, Status, Info), kono ta Required na. Settings e sign-in / 1 response limit / email collect **bondho**. 2) Form e ⋮ -> **Get pre-filled link**, 3 ta proshne `a`, `b`, `c` likho -> Get link -> link copy koro. Link e `entry.111=a&entry.222=b&entry.333=c` moto thakbe. 3) `playlist/config.json` e boshao: `"reportUrl"`: `https://docs.google.com/forms/d/e/FORM_ID/formResponse` (viewform er jaygay formResponse), `"reportEntryChannel"`: `entry.111`, `"reportEntryStatus"`: `entry.222`, `"reportEntryInfo"`: `entry.333`. 4) Form er Responses tab -> Google Sheets link koro, shekhane report dekhbe.
- Ek channel er ek-i uttor ek phone theke 6 ghontar moddhe ekbar jay (spam thamate). Notun APK lagbe.
### C. Kids ar FM channel add korar tool
- Actions -> **Add wanted channels (tested links only)** -> **list** dropdown theke `hindi`, `kids` ba `fm` bachho -> Run workflow. India-only link er jonno include_unverified tick koro.
- `kids`: naam `tools/wanted_kids.txt` e. iptv-org er Kids list + `tools/sources.txt` theke khuje, test kore, `Kids` group e jore. Report `playlist/ADDED-kids.md` e.
- `fm`: naam `tools/wanted_fm.txt` e (`Naam | khujar shobdo`). radio-browser.info (India) theke stream khuje test kore `FM Radio` group e jore. Report `playlist/ADDED-fm.md` e. Radio Nasha 94.3 ar Ishq FM 104.8 oi list e ache.
- Upload korar somoy `playlist/` folder tomar repo er shesh version diye replace kora hobe na, ei zip e tomar latest `channels.m3u` already deya ache.

## 20. Fixed21: "channel app e dekha jay na" check
- List er ekdom niche (version er niche) ekhon duto line dekhay: `Playlist: OWNER/REPO` (app ta kon GitHub repo theke playlist pore) ar `loaded from GitHub: N links` / `offline copy` / `GitHub list not reachable - showing the built-in copy`.
- `OWNER/REPO` tomar asol repo na hole, ba "not reachable" dekhale: repo **Public** kina dekho, ar ei repo theke build kora APK install koro.
- "loaded from GitHub: 205 links" dekhale kintu channel na dekhale, app e ⟳ chapo ba app band kore abar kholo.

## 21. Fixed22: security hardening
- **Update install**: app ekhon APK download er por, installer khola-r age check kore: (1) link `https` kina, (2) file ta SA-TV kina, (3) **tomar signing key** diyei sign kora kina, (4) `playlist/config.json` er `apkSha256` fingerprint (build workflow nijei likhe) milche kina. Kono ta na mille install hoy na.
- **Report**: shudhu `https://docs.google.com/forms/...` e jay.
- **Playback service**: onno app SA-TV er player control korte pare na (shudhu SA-TV nijei ar system notification/lock screen).
- **Manifest**: `allowBackup=false`.
- **Workflow**: `check-channels.yml` theke GitHub Issues trigger soriye deya hoyeche (je keu issue khule workflow chalate parto). Checker tool ekhon localhost / private IP te kono link test kore na.
- `.gitignore` jora hoyeche: `*.jks`, `*SECRET*`, `.env` ityadi vul kore repo te upload hobe na. (Web upload e `.gitignore` kaj kore na, tai keystore/secrets file kokhono repo te upload koro na.)
- Pure signing key: backup rakho (pen drive / password manager). Haralei purano user der update install hobe na. Keu pele tomar naame update pathate parbe.

## 22. Fixed23: Share button ar blog link
- Phone e header e search (⌕) er pashe **Share** icon. Chaple WhatsApp, Telegram, Messenger, SMS ityadi share menu khole, ar app er download link pathay: `https://github.com/OWNER/REPO/releases/latest/download/SA-TV.apk` (OWNER/REPO app build er repo theke nijei nay). Prothom release publish na korle ei link kaj korbe na. Android TV te share button nei.
- Blog (`itsupportbangla.blogspot.com`) app khulle **nijer theke browser e khole na**. Tar bodole: (1) prothom install er por ekbar "Open blog / Not now" popup, (2) list er niche "Visit our blog" link. Blog URL bodlate `app/src/main/java/com/bengaliptv/Share.kt` er `BLOG_URL`.
- Tomar `playlist/channels.m3u` e 3 ta channel er group naam vul chhilo (`Indian Bengala`, `indian Bengali`), `Indian Bengali` kore diyechi, noile oi channel category te dekhato na.

## 23. Fixed24: dashboard (koto user, kon desh/shohor, online, download)
Dashboard = **Firebase console** (console.firebase.google.com). Shudhu tomar Google account diye khola jay, onno keu dekhte pabe na.
### Ekbar setup
1. console.firebase.google.com -> **Add project** (Google Analytics on rakho).
2. Project e **Add app -> Android**. Package name likho exactly: `com.bengaliptv`. App register koro.
3. **google-services.json** download koro. Eta GitHub repo te `app/` folder e upload koro (path: `app/google-services.json`). Eta na dile statistics bondho thake, build e kono error ashe na.
4. Build workflow chalao (publish tick) ar notun APK install koro. Prothom start e "Help improve SA-TV?" popup ashbe, **Allow** chapo (nijer phone theke test korte).
### Dashboard e ki dekhbe
- **Analytics -> Realtime**: ekhon koto jon online (last 30 minute), kon desh/shohor.
- **Analytics -> Dashboard**: koto active user (din/shaptaho/mash), desh onujayi user.
- **Analytics -> Events -> `channel_play`**: kon channel/category shobcheye beshi dekhe (parameter `channel`, `category`). `share_tap`: koto bar share chapa holo. Parameter dekhte Custom definitions e `channel` ar `category` register korte hobe (ekbar).
- Notun data Realtime e kichu second e ashe. Baki report e 24 ghonta porjonto deri hote pare.
### Download koto
- GitHub: `https://api.github.com/repos/OWNER/REPO/releases` kholo (browser e), prottek release er `SA-TV.apk` er `download_count` dekhbe. Eta tomar share link ar in-app update er download gulo-o gone, tai eta "unique user" na.
### Sabdhan
- Shudhu je user "Allow" chapbe tar data ashbe, tai total user er cheye kom dekhabe.
- Location approximate (IP theke desh/shohor), GPS na.
- `PRIVACY.md` e privacy policy template ache. Eta nijer blog e page hishebe publish koro, ar email boshao. AdMob/Play Store e policy link lage.

## 24. Fixed25: 4 channel + 20 Movies + 30 Entertainment (tested links)
- Actions -> **Add wanted channels (tested links only)** -> **list = hindi_more** -> **include_unverified** tick -> Run workflow.
- Tool iptv-org Hindi list theke: (1) `tools/wanted_extra.txt` er naam (Epic Crimes, History TV18 HD, Zee Horror Nights, Zee Dill Se), (2) **Movies** category theke 20 ta, (3) **Entertainment** category theke 30 ta channel khuje, prottek link test kore `Hindi` group e jore. Playlist e already thaka channel abar jore na. `Geo-Blocked` ar `Not 24/7` tag wala channel pick kora hoy na (kintu naam dewa History TV18 HD tool khuje, India-only hole test e fail korte pare, tai include_unverified).
- Test e fail korle (India-only) include_unverified tick thakle shobcheye bhalo quality er untested link diye sonkha purn kore, report e "not verified" lekha thake.
- Report: `playlist/ADDED-more.md`. Sheshe "Categories found in the main list" dekhabe, jodi category naam (Movies/Entertainment) onno rokom hoy tahole ekhane dekhe `ADD_PICK` bodlano jabe.
- Tool ekhon playlist e thaka "same naam + same link" duplicate line o soriye dey (report e "Duplicate lines removed").

## 25. Fixed26: ad soriye deya, notification, report setup
- **Ad (AdMob)** puro soriye deya hoyeche. App e kono ad ashbe na.
- List er niche "Playlist: repo naam / loaded from GitHub" line ar dekhabe na.
### A. "Channel not working? Yes/No" report setup (ekbar, 5 minute)
1. forms.google.com e notun form banao. 3 ta "Short answer" proshno: `Channel`, `Status`, `Info` (kono ta Required na). Form Settings e: sign-in lagbe na, 1 response limit bondho, email collect bondho.
2. Form er upore ⋮ (3 dot) -> **Get pre-filled link**. Proshno gulor uttor e likho: Channel -> `channel`, Status -> `status`, Info -> `info`. **Get link** -> **Copy link**.
3. GitHub -> Actions -> **Set report form (channel working? Yes/No)** -> Run workflow -> link ta paste koro -> Run.
4. Form er **Responses** tab -> Sheets icon -> Google Sheet e sob report dekhbe (kon channel, Working/Not working, link). Notun APK lagbe na.
- Setup na thakle player e "Channel not working?" chaple "Reports are not available right now" dekhay.
### B. Notification pathano (Firebase chhara, free)
- Actions -> **Send notification to all users** -> Run workflow -> Title, Message, (chaile https link) likho.
- App protiti ~3 ghontay background e config check kore, notun hole phone e notification dey. Mane **instant na**, kichu ghonta lage. Phone notification bondho rakhle (ba Android 13+ e Allow na dile) next bar app khulle popup hishebe dekhay.
- Notun install kora phone puroni notification dekhbe na.
- Instant push chaile Firebase Cloud Messaging lagbe (free, kintu google-services.json lage).
### C. Channel add
- Actions -> Add wanted channels -> list: `hindi`, `hindi_more`, `bengali` (tools/wanted_bengali.txt), `kids`, `fm`.
- Playlist e 2 ta vul group naam thik kora hoyeche (`Indian Bangla` -> `Indian Bengali`, `Entertainment;Kids` -> `Kids`), noile oi channel kono category te dekhato na.

## 26. Fixed29: asol phone notification + report fix
- **Report**: `reportUrl` e `.../viewform?...` link boshano thakleo app ekhon nijei `.../formResponse` kore nay. Tobuo form er 3 ta proshno **Short answer** hote hobe (Multiple choice / Dropdown hole channel er naam reject hoy).
- **Notification (Firebase chhara)**: "Send notification" workflow chalale app ekhon asol phone notification dey (app khola thakle sathe sathe, bondho thakle ~15 minute er moddhe, phone er battery setting allow korle). Android 13+ e prothom bar "Allow notifications" chapte hobe. Notification bondho thakle popup dekhay.
- **Instant push (Firebase Cloud Messaging, free)**: 1) console.firebase.google.com e project banao (Google Analytics ichchhe hole off rakhte paro), 2) Add app -> Android -> package `com.bengaliptv`, 3) `google-services.json` download kore GitHub e `app/google-services.json` e upload koro, 4) notun APK build + publish, 5) Firebase -> **Messaging** -> New campaign -> Notifications -> title/text likho -> Target: **App `com.bengaliptv`** -> Send. App bondho thakleo (force stop chhara) phone e sathe sathe notification ashbe.

## 27. Fixed31: nijer FREE dashboard (Cloudflare, kono subscription / card lage na)
Dashboard e dekhbe: **online now**, active 24h / 7d / 30d, total user, **kon desh ar kon shohor**, app version, ar **APK download count**. Shudhu tumi dekhbe (secret key diye khulte hoy).
Kivabe kaj kore: app "Allow" chapa user der phone theke prottek ~5 minute e ekta anonymous ping pathay (random id, app version, phone/TV). Cloudflare desh/shohor nijei jane. IP address save hoy na.
### Ekbar setup (10-15 minute, shob browser e)
1. dash.cloudflare.com e free account khulo (card lage na).
2. **Workers & Pages -> Create -> Create Worker** -> naam `satv-stats` -> **Deploy**. Tarpor **Edit code** -> puro code muche `cloudflare/worker.js` file er sob code paste koro -> **Deploy**.
3. **Storage & databases -> D1 SQL database -> Create** -> naam `satv` -> Create. (Table nijei toiri hoy, SQL lagbe na.)
4. Worker `satv-stats` -> **Settings -> Bindings -> Add -> D1 database** -> Variable name exactly `DB` -> database `satv` -> Save.
5. Worker -> **Settings -> Variables and Secrets -> Add**: (a) Type **Secret**, naam `DASH_KEY`, value = ekta lomba random text (kom pokkhe 20 akkhor, kauke dio na). (b) Type **Text**, naam `GITHUB_REPO`, value = `sovandey/SA-TV_Mobile_version_onlineplaylist` (download count er jonno). Deploy.
6. Worker er URL copy koro (`https://satv-stats.XXXX.workers.dev`). Browser e kholo: `https://satv-stats.XXXX.workers.dev/dash?key=TOMAR_DASH_KEY` -> dashboard ashbe (prothome shob 0).
7. GitHub `playlist/config.json` e ekta line jore dao: `"statsUrl": "https://satv-stats.XXXX.workers.dev",`
8. Notun APK build + publish. User ra prothom start e "Help improve SA-TV?" popup e **Allow** chapbe. Nijer phone e Allow chapo, 1-2 minute por dashboard e "Online now 1" dekhbe.
### Free limit (Cloudflare Workers Free + D1)
- 100,000 request/din, D1 100,000 write/din, 5 million read/din. Eta onek hajar user er jonno jothesto. Limit pouchale query fail kore, **taka katey na**, porer din (UTC 00:00) abar chole.
- Dashboard er boro sonkhya gulo 10 minute cache hoy, "online now" 30 second por por update hoy.
### Sabdhan
- Dashboard er link (`?key=...`) kauke dio na. Key bodlate Cloudflare e `DASH_KEY` bodlao.
- Shudhu je user "Allow" chapbe tar data ashbe, tai asol user er cheye kom dekhabe.
- Shohor approximate (mobile network e kokhono onno shohor dekhay), desh prai thik.
- Kew chaile fake ping pathate pare (sonkha barano), tai eta dekhar jonno, hisab er jonno na.
- Download count GitHub release er APK download gune (repeat download ar in-app update soho), unique manush na.
- Firebase Analytics ar lagbe na, `google-services.json` na dilao cholbe. (Instant push notification er jonno Firebase Messaging alada, section 26.)

## 28. Fixed32: "Select tracks" menu + Slow internet mode
- Player e quality pill (AUTO) chaple ekhon **Select tracks** window khole: **VIDEO** tab (None / Auto / prottek quality, resolution + Mbps, checkbox) ar **AUDIO** tab (audio track thakle).
- Ekadhik quality tick dile player shudhu oi gulor moddhe auto chole (jemon 480p + 360p tick koro, 720p te jabe na).
- **Slow internet mode** (niche switch): stream e ekadhik quality thakle shobcheye kom ta nei, ar live theke ~30 second pichone thake jate kom atke. Notun channel e-o on thake. Apply chaple channel ta abar shuru hoy.
- **Jodi channel e shudhu ekta quality (jemon sudhu 720p ba 1080p) thake**, tahole nicher quality nei, menu te "only one video quality" likha thake. Tokhon slow mode shudhu kom atkate help kore, kintu internet speed stream er bitrate er cheye kom hole kono app e-i smooth cholbe na. (Quality kombanor jonno server e lower quality stream lage, seta channel er source theke ashe.)
- "None (no video)" video bondho kore, shudhu awaj. HLS e video segment tao download hoy, tai data kom bachay na (shudhu screen kalo).

## 29. Fixed33: security hardening (dashboard)
- **Dashboard key web address e jay na**: ekhon `https://<worker>.workers.dev/dash` kholo, tarpor key ekbar likho (tab bondho hole abar chay). Purano `/dash?key=...` link ar kaj kore na, bookmark bodlao. Key ta browser history / log e thake na.
- **Fake ping theke bachano**: prottek din max `MAX_NEW_PER_DAY` (default 3000) ta notun device nibe. Beshi hole notun gulo refuse hoy, ager user der ping thik thake. Chaile Worker e Text variable `MAX_NEW_PER_DAY` dao.
- **Worker bodlano**: Cloudflare -> satv-stats -> Edit code -> puro purano code muche notun `worker.js` paste -> Deploy. (App bodlate hobe na.)
- `.github/dependabot.yml`: GitHub maase ekbar library/Action er notun version er pull request khole dey. Merge korar age build kore dekho.
- `PRIVACY.md` notun app er sathe mele (Firebase Analytics ar ad bad, Cloudflare stats jora).
- **GitHub e chalu koro**: Settings -> Code security -> **Dependabot alerts** ar **Dependabot security updates** on. Kono library te security bug dhora porle GitHub nijei janay (free).
- **Tomar GitHub account e 2-step verification (2FA) chalu koro** (Settings -> Password and authentication). Keu account pele notification, playlist, config shob bodle dite parbe.

## 30. Fixed34: user report diye shotti channel replace (shohoj, free)
**Keno dorkar:** GitHub er test server USA te. Bangladesh/India-only channel (BDIX ityadi) oi server theke kokhono khule na, tai "Replaced automatically: 0" ashe. Tumi nijer user ra kintu bujhe channel cholche kina. Eta oi user der "Is this channel working? Yes / No" uttor diye channel thik kore.
### Ekbar setup
1. Google Sheet (form er Responses sheet) kholo -> **File -> Share -> Publish to web**.
2. Link tab e: sheet tab bachho (jemon "Form Responses 1"), format **Comma-separated values (.csv)** -> **Publish** -> link copy koro.
   (Eta public hoy: channel naam, Working/Not working, app version, link thake. Kono personal info (naam, phone) form e rakhbe na.)
3. GitHub repo -> **Settings -> Secrets and variables -> Actions -> Variables -> New repository variable**: naam `REPORTS_CSV_URL`, value = oi link.
4. `.github/workflows/apply-reports.yml` hate create koro (hidden folder), ar `tools/apply_reports.py` upload koro.
5. Actions -> **Apply user reports (fix broken channels)** -> Run workflow. Tarpor `playlist/REPORTS.md` dekho.
### Ki kore
- Cholbe prottek 6 ghontay ar hate chalano jay.
- Last 14 din er report dhore. Je channel e kom-pokkhe **3 ta "Not working"** ar "Not working" ta "Working" er **2 gun** ba beshi, oi channel er jonno iptv-org (Bengali/Hindi list, tools/sources.txt) theke notun link khuje, **test kore**, shudhu working gulo **prothome** boshay. **Tomar purano link gulo backup hishebe thake** (app nijei porer link e jay), kichu delete hoy na.
- Fake report diye kharap kora jay na: shudhu "tested working link prothome" jora hoy.
- India/Bangladesh-only link USA theke test fail hoy. Workflow chalate **include_unverified** tick dile shobcheye bhalo untested link prothome boshbe ("not verified" lekha thakbe).
- `playlist/REPORTS.md`: kon channel kotobar report holo, ki replace holo, kon channel er replacement paoa jay ni (tumi nijer link dao).
- Je channel automatic list (iptv-org) theke ashe, tomar playlist e nei, tar report "not in your playlist" e dekhay. Oi channel add korte add-channels workflow use koro.

## 31. Bangladesh channel iptv-org theke, prottek ghontay (Fixed35)
- Workflow: **Sync Bangladesh channels (iptv-org, every hour)** (`.github/workflows/sync-bangladesh.yml`, hate create korte hobe). Prottek ghontay nijei chole, hate-o chalano jay (Actions -> Run workflow).
- Source: `https://iptv-org.github.io/iptv/countries/bd.m3u` (iptv-org er public Bangladesh list).
- Ki kore:
  1. List e ja channel tomar playlist e nei, shegulor link **test kore**, shudhu je **link chole** segulo `Bangladesh` group e jore (max 2 ta link, bhalo quality age). Kharap link / chole na emon channel add hoy na.
  2. Tomar Bangladesh channel er **shob link** fail korle, iptv-org theke tested working link **prothome** boshay. Tomar purano link backup hishebe thake.
  3. `[Not 24/7]` ar adult channel bad. Kono channel kokhono **delete** hoy na.
- Report: `playlist/SYNC-BD.md` (kon channel add holo, kon gulo fix holo, kon gulo ekhono kharap).
- **Seema:** test server USA te, tai je link shudhu Bangladesh er bhetor khole (BDIX), oigulo test e pass korbe na, tai add hobe na. Eta shobar jonno ek-i (tomar user der phone e chollew USA theke fail hole add hobe na).
- GitHub public repo te 60 din kono activity na thakle schedule workflow bondho kore dey. Bondho dekhle Actions tab e "Enable workflow" chapo.
- Ei workflow ar check-channels (3 ghontay) ek shathe chole na (ek-i `playlist-agent` queue). Check interval 1 ghonta korte `check-channels.yml` e cron `0 */3 * * *` ke `0 * * * *` koro.

## 32. Low internet er jonno (Fixed37)
- Prottek stop er por player ekhon 12 second video jomiye tarpor chole (age 5 second), tai bar bar atke na.
- Stream 2 minute e 3 bar atkale app nijei **Slow internet mode** chalu kore (shobcheye kom quality, beshi buffer), ekbar prottek app start e. Quality menu theke bondho kora jay.
- Stream e shudhu ekta quality thakle kom quality nei: er jonno kom quality er alada link lagbe.

## 33. Fixed38: New Year 2027 logo
- Sob jaygay notun logo: app icon (adaptive + purano phone + round), TV banner, splash, header, TV menu, watermark, radio screen.
- Splash animation: logo zoom-in, breathing, sona-r rong er shine, sona-r sparkle uthe twinkle kore, 3 ta firework phate.
- Notun logo er jonno ei file gulo replace hoy: `drawable-nodpi/satv_logo.jpg`, `satv_splash.jpg`, `tv_banner.png`, `ic_launcher_fg.png`, `mipmap-*/ic_launcher*.png`, `values/ic_bg.xml`, `LogoAnim.kt`.
- Purano Christmas logo e phirte `SA-TV_Fixed36_christmas_logo.zip` er file gulo abar upload koro.
