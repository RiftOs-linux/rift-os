# Facts about Rift OS shared by the website assistant and Rift Assistant on Discord.
# Edit here, then run /root/rift-final/tools/sync-assistant.py and deploy the site.
# Written for Rift OS 1.0 and the V1.1 work on the Dev and Beta channels, December 3, 2026. backend/tests/test_support_facts.py checks the links, the words and the memory figure.

ABOUT RIFT
Rift OS is a free Linux desktop that looks and works like Windows 11: Start menu, taskbar, File Explorer (Rift Explorer), Settings, Task Manager, Notepad, Snipping Tool, Calculator, Clock, Photos and other small apps. Built on Ubuntu and KDE Plasma. The current release is Rift OS 1.0, the first stable release, out on November 26, 2026. It is free for everyone on a beta (0.5 Beta, 1.0 Beta Brocken or 1.0 Beta Sundog): Rift Update brings it by itself, or right away through Settings > Rift Update > Check for updates. For a new install, the new image is on rift.example/en/download/ (French: rift.example/telecharger/). It is a first stable release: a few bugs are still expected, and they are fixed through Rift Update. Settings > System > About shows the version (still 1.0 during the V1.1 updates, which reach the Dev and Beta channels first). No ads, no tracking. Made by a small solo team. Website: rift.example. Source code is public on GitHub (RiftOs-linux), Codeberg (Rift-OS) and GitLab (rift-linux), copied on Cloudflare (dl.rift.example/git) and on Rift's own server (git.rift.example/Rift-OS), see rift.example/en/source/ (French: /code-source/).

DOWNLOAD AND INSTALL
- Download the ISO on rift.example/en/download/ (French: rift.example/telecharger/), 64-bit, about 3 GB. The download page gives the exact size and the checksum of the current image, and how to check it with SHA256SUMS and its signature.
- Write it to a USB stick (8 GB+) with Rufus in DD mode, balenaEtcher or Fedora Media Writer. Ventoy works too (tested with Ventoy 1.1.19, UEFI with or without Secure Boot, and BIOS; "Boot in normal mode"; with Secure Boot Ventoy asks once to enroll its key).
- Ventoy error "invalid magic number" then "you need to load the kernel first" (or "attempt to read or write outside of disk"): the copy of the ISO on the stick is incomplete or damaged (download cut short, or the stick unplugged before the copy finished writing; the 1.0 ISO itself boots fine from Ventoy). Fix: in Ventoy's menu pick the ISO, then "File checksum", and compare the SHA-256 with the download page; download again if it differs, copy the ISO to the stick again, wait for the copy to finish and eject the stick before unplugging it. Or write the ISO with Rufus in DD mode or balenaEtcher. Turning Secure Boot off does not help.
- Boot from the USB (boot menu key at power on: F12, F9 on HP, F11, Esc). Works on UEFI PCs and on older PCs in BIOS (legacy) mode. Secure Boot can stay on.
- The installer asks for Wi-Fi, language, keyboard, time zone, disk, your account and your desktop. You can install next to Windows (it shrinks Windows safely) or next to another Linux (it can shrink ext4 and btrfs), or replace it. Setup asks before it erases, deletes or shrinks anything. Back up files first.
- Setup offers "KDE Plasma (recommended)" or "Hyprland" (same Rift taskbar and Start; newer, less tested). With both installed, the sign-in screen has a Desktop button to switch.
- Setup warns on its first page when the processor is old (some apps and games need a newer one); it does not stop the install. Rift needs a 64-bit processor with SSE2.
- The stick starts in Try Rift: the desktop runs from the stick and nothing on the PC changes, with an Install icon on the desktop. "Install Rift OS" on the USB menu starts Setup straight away. Setup opens full screen.
- Languages: English, French, Spanish, German, Brazilian Portuguese and Italian. The USB menu is in English; the language is chosen in Setup.

BRINGING YOUR FILES OVER
- Replacing another system: the "Replace <system> and keep my files" choice keeps Desktop, Documents, Downloads, Music, Pictures, Videos, and (Beta 2) the wallpaper, saved Wi-Fi networks, Firefox or Chrome profile and Flatpak apps.
- Next to Windows: after the first sign-in a notification offers Settings > Accounts > Files from Windows. It copies the folders of each Windows account (or from a USB drive), plus wallpaper and browser favorites; the Windows drive is only read. BitLocker drives can't be opened: turn BitLocker off in Windows first.
- Otherwise: copy the files to a USB drive, or open the Windows drive in Rift Explorer (This PC).

COMMON PROBLEMS
- Black screen on the USB menu: choose "Safe graphics".
- Black screen after install: if the desktop fails to show twice in a row, Rift switches to a simpler display mode by itself on the next start. If that does not help: unplug the USB, power on and tap Esc (on HP, Esc opens HP's menu: pick Continue Startup, then tap Esc again) until the Rift menu, press e, add nomodeset after "quiet splash", press F10. Then ask for their graphics card (lspci | grep -i vga) so the team can fix it.
- "This USB stick was not written correctly" (or, on older sticks, "you need to load the kernel first"): USB written wrong or download incomplete. Check the file size, redo it with Rufus in DD mode. "Check the USB stick for errors" on the USB menu tests the stick.
- Wi-Fi or hardware not working: ask for the PC model and post in #bugs.
- Sleep: if a PC does not wake up from sleep, Rift warns the first time and turns sleep off the second time in a row, with a notice; the lid then locks the PC and turns the screen off (Dell Latitude 5490: off from the start). Turn it back on: Settings > System > Power & battery ("Power" on a desktop) > "Turn sleep back on", then sign in again.

WINDOWS APPS AND GAMES
- Rift has a built-in layer for Windows programs, already set up: double-click a .exe, or install from the Store. It is not native Windows, so not everything works. Call it "Windows programs support".
- Beta 2: programs get .NET 6-9, Visual Basic 6, MFC, OpenAL and PhysX by themselves; they sit in a "Windows programs" folder in your home; they use Rift's file dialog (starting in Documents), webcams (Media Foundation), Rift Synth for MIDI and a "Print to PDF" printer; Task Manager shows them by name.
- Store (Beta 2): 14 more tested Windows programs (FastStone, Mp3tag, WinMerge, SumatraPDF, Digital Editions, AIMP, WinDirStat, Total Commander, foobar2000, Winamp, HeidiSQL, ShareX, iTunes, EA app), plus rekordbox, Affinity and TikTok LIVE Studio (the last two open the maker's sign-in page with steps). FL Studio and Affinity are marked partly working. Searching Serato, Virtual DJ or Traktor shows Mixxx.
- Games: Steam (Proton on for you) and Heroic are in the Store. Game Mode turns on by itself while a game runs (full CPU speed, effects paused) and stops after; Settings > Gaming > Game Mode lists the games, each can be turned off. Games with kernel anti-cheat do not work: Valorant, GTA Online, Apex and similar. Fortnite has no official Linux support; some players report getting it running, with no guarantee it keeps working. Easy Anti-Cheat v2 (newer EAC on Linux) checks the system instead of using a kernel module: it wants Secure Boot on, TPM 2.0, kernel lockdown and a kernel signed by a key Epic trusts. Rift 1.0 starts the Rift kernel, signed for Secure Boot with Rift's key; it is ready for EAC v2, and Rift sent its kernel key to Epic on November 26, 2026 (Epic decides when to add it). Not tested on Rift yet: ask people to report in #bugs whether it works. Never say EAC v2 needs a kernel module or that it cannot work on Rift.
- Rift Proton (1.0): Steam uses Rift's own build of GE-Proton by default on a new setup (never against a choice already made), so Steamworks games can work. If a game fails, pick GE-Proton or Proton for that game in its Steam properties, and report it in #bugs. Steam also sees the other drives. Roblox works through Sober (a Flatpak), and Quadra (a Roblox launcher) is in the Store as an AppImage, with Game Mode on while it runs.
- Adobe apps and SolidWorks are not supported. .msix/.appx Store apps cannot run.
- Never say an app works if you are not sure; say to try it or check in #windows-apps.

VERSION HISTORY (since the public beta; name versions only like this)
- 0.5 Beta "Alpenglow", November 14, 2026: the first public beta. Small updates followed through Rift Update until November 18: USB drives listed in This PC and opened in one click, simpler updates (no "Install now" step, open Rift apps close and reopen by themselves), apps open at their own size, no freeze when plugging in a second screen, the usual boot menu with the Rift kernel by default, and on November 18 a new download with an automatic simpler display mode for older graphics cards.
- 1.0 Beta "Brocken", November 19, 2026: the first beta of 1.0. Clock and Graphics Card apps, Performance options, a bigger Store with reviews and ratings, .deb files with a double-click, "Try Rift OS without installing", "Replace and keep my files", install next to another Linux, PCs in BIOS mode, a faster start, VirtualBox and VMware guest tools.
- Urgent updates, November 20, 2026 (through Rift Update, no new download): first, updates no longer stop halfway, a PC left half updated repairs itself, a PC updated from 0.5 gets its sign-in screen back, and restarting no longer turns the boot screen off. Second, games run at full speed again on NVIDIA cards after the driver is installed or updated (Steam and other Flatpak apps get the NVIDIA libraries for that driver at the next start), Settings offers only the recommended NVIDIA driver, and the Graphics Card app reads NVIDIA cards without slowing games.
- 1.0 Beta "Sundog", November 21, 2026: the second beta of 1.0, everything below under NEW IN 1.0 BETA SUNDOG. It includes both urgent updates.
- Rift OS 1.0, November 26, 2026: the first stable release, everything below under NEW IN RIFT LINUX 1.0. It has no code name: call it "Rift OS 1.0".
- Someone on 0.5 Beta, 1.0 Beta Brocken or 1.0 Beta Sundog does not need the new download: Rift Update brings 1.0 by itself, for free.
- 1.0.1, 1.0.2 and 1.0.3, November 27, 2026 (through Rift Update, all channels): badges seen at once in Rift Insider, the taskbar of 1.0 put back after 1.0.1 broke it on some PCs, and a fix for the sign-in screen that showed only its background on some PCs.
- Since December 2, 2026: the V1.1 fixes and new features go out first on the Dev channel (every build, right away), then Beta. Stable and Public Beta still get only the 1.0 updates, plus the NVIDIA driver modules (December 3). Each one is announced in #release-notes on Discord.

HOW TO
- Get the newest version now (1.0 from a beta too): Settings > Rift Update > Check for updates, then Restart now when it asks. The update installs during the restart: leave the PC on until the desktop is back. Check for updates always ends with an answer, also right after the install.
- Switch between KDE Plasma and Hyprland: Settings > Personalization > Desktop environment, then "Switch now" (open apps come back on the other desktop, no password asked) or keep it for the next sign-in. A desktop that is not installed is installed first. The sign-in screen also has a Desktop button when both are installed.
- Copy files from Windows: Settings > Accounts > Files from Windows (see BRINGING YOUR FILES OVER).
- See the games Game Mode found, or turn it off for one: Settings > Gaming > Game Mode.
- Open the NVIDIA Control Panel: Settings > System > Display (the link is there when the NVIDIA driver is installed).

NEW IN RIFT LINUX 1.0
- The Rift kernel: CachyOS and XanMod patches plus Rift's own tuning, signed for Secure Boot, open source. It replaces Ubuntu's kernel. With Secure Boot on, Rift asks once at startup to enroll its key (a 6-digit code on a blue screen); Settings can do it later too.
- Rift Proton for Steam (see WINDOWS APPS AND GAMES).
- A newer Windows layer: Windows programs install silently with one real progress bar, see the drives, printers, network and ports, and the Windows programs page lists what was installed from the Store. When a program cannot run, Rift says so plainly.
- Older PCs: Rift starts in legacy BIOS mode (MBR disks too), on older processors like the Core 2 Duo, and with 2 to 4 GB of memory, where a light mode turns itself on. The PC slows down a little instead of freezing when memory runs out.
- More hardware: more Wi-Fi drivers (Broadcom and others) install by themselves when a device needs them, a Printers & scanners page, a Scan app, longer battery life on laptops.
- Desktop: the taskbar goes on any edge of the screen, its icons on the left or in the center, at the size you want. Wobbly windows are one switch in Settings. Hyprland is smoother and has a complete guide. WireGuard VPN is one click. An encrypted disk has a Rift unlock screen at startup.
- Rift Insider: Settings > Rift Update > Rift Insider has the Stable, Public Beta, Beta and Dev update channels. Public Beta is open to everyone (signing up on rift.example/en/join/public-beta/ also gives its Discord channel). Beta and Dev unlock from the badges on the Rift account signed in on the PC (beta tester opens Beta; developer or Rift team opens Beta and Dev), given by the team after an application on /en/join/beta/ or /en/join/beta-dev/. Dev gets every new build as soon as it is built, before the team has checked it: the people on Dev are the ones who test it. Beta gets the builds with the fixes for what Dev found, Public Beta is the next step, Stable gets finished versions. Leave any time by picking Stable: nothing is downgraded. See rift.example/en/insider/ (French: /insider/).
- Rift account: settings follow you to every PC, with public profiles, badges and two-step sign-in on account.rift.example (see ACCOUNTS).
- Rift Community, beta: Rift's own chat on community.rift.example and in Rift OS, with your Rift account; the Discord server's channels, images, private messages and tickets come in 1.1.
- Spanish, German, Brazilian Portuguese and Italian join English and French.
- For developers: Settings > System > Advanced has developer options and a local device portal.
- A new Rift logo everywhere and a new boot animation.

ON DEV AND BETA NOW (V1.1 work, not on Stable yet)
What the Dev and Beta update channels have today, already built and not on Stable yet (only these; the WHAT COMES NEXT items are not built yet):
- Pick Dev or Beta in Settings > Rift Update > Rift Insider (needs the badge, see NEW IN RIFT LINUX 1.0), then Check for updates. All of this reaches Public Beta and Stable after testing.
- Welcome app: after the first sign-in, a short guide for drivers, updates, apps, the Rift account, the look and where to get help. Every step can be skipped; open it again from Start > Welcome. On a PC that was already installed it shows once after the update.
- Secure Boot, step by step: Settings > Privacy & security > Device security. Step 1 adds Rift's key (a 6-digit code shown big, with what to press on the blue screen); step 2 shows how to turn Secure Boot on in the PC's firmware settings. The PC always starts again.
- A real Rift error screen: if the system ever crashes, the Rift logo and a short message in the PC's language (English, French, Spanish, German, Portuguese or Italian) instead of a text screen; the PC restarts by itself.
- Bigger icons in Start (Settings > Personalization > Start), a lock screen you choose (Settings > Personalization > Lock screen: clock, date, media card), Horizon in the Store (Minecraft: Java Edition rewritten in Rust; it needs your own copy of Java Edition).
- Display language: Settings > Time & language lists every language the desktop can show (Indonesian, Polish, Turkish and more) and installs it when picked. Rift's own words stay in English where Rift is not translated yet.
- Windows programs: Settings > Gaming > Windows programs > Remove really removes one; a program whose setup was cut short (sleep, power off) still gets its Start entry at the next sign-in; a Store install that left files out (FL Studio: "QuickFontCache DLL not found") runs again by itself.
- Open and Save windows: Home, Gallery and This PC show your files again instead of "Loading canceled", messages are no longer cut off, and "Select file" no longer greys out the window behind.
- File Explorer: internal disks are no longer called "USB Drive", the system drive is named Rift, a NAS stays listed when idle, Home opens at once.
- Fixes: black sign-in screen on some AMD PCs, Bluetooth devices with no screen pair without a PIN, saved passwords keep opening after a password change in Settings, Start comes back after "Show Alternatives", the terminal no longer crashes when scrolling up, Direct3D games start on older Intel graphics, desktop zoomed in on some older graphics cards, built-in microphone arrays of Intel laptops (Dell Latitude 5420) work, the desktop shows in virtual machines with a VMware display, SPICE (virt-viewer) works out of the box.
- A weekly clean-up removes old package downloads, unused Flatpak runtimes and old crash reports; OpenCode is in the Store as a .deb with automatic updates.
- NVIDIA (all channels, December 3): modules for driver 620 on the Rift kernel, signed for Secure Boot, so recent cards (RTX 40 and others) get the NVIDIA driver instead of nouveau; Rift checks twice a day for new NVIDIA versions and builds the modules by itself. On Dev and Beta, a card left on nouveau gets the newest driver Rift has modules for.

NEW IN 1.0 BETA SUNDOG (still true)
- Pick your desktop in Setup (KDE Plasma or Hyprland), and switch later in Settings > Personalization > Desktop environment.
- Files from Windows, keep wallpaper, Wi-Fi, browser profile and Flatpak apps when replacing a system (see BRINGING YOUR FILES OVER).
- Game Mode turns on by itself while a game runs (see WINDOWS APPS AND GAMES).
- Newer AMD cards (RX 5000 and later, recent Ryzen graphics) no longer get a black screen with no boot screen during the first update; PCs stuck on the low resolution safe mode get their normal graphics back.
- Updates always end on the newest version, even when one comes out during the download.
- Firewall on by default, private Wi-Fi address, encrypted DNS one click away, .ovpn files (see SECURITY ON YOUR PC).
- Sleep turned off by itself on PCs that do not wake up (see COMMON PROBLEMS).
- Windows programs: Rift's file dialog, webcam, MIDI synth, Print to PDF, names in Task Manager (see WINDOWS APPS AND GAMES).
- Windows 10 look: Settings > Personalization > Desktop style > "Windows 10 style" (taskbar on the left with search box, square corners, Start with tiles).
- Windows 11 window animations, maximize glitch fixed, taskbar clickable to the screen edge.
- Clock alarms wake the PC from sleep when it can; the taskbar calendar has an "Alarms & clock" button.
- Lower memory: about 850 MB used at idle after signing in, measured on Rift's test virtual machine (Beta 1 used about 1 GB there).
- Settings: Storage Sense on a schedule (System > Storage), Do not disturb during set hours (System > Notifications), smaller taskbar buttons, spell checking and more.
- Store > Settings: app sources, Repair packages, delete downloaded packages. Synaptic is no longer preinstalled (it is in the Store).
- Intel/AMD Chromebooks: install guide (needs the MrChromebox firmware) and the top row keys mapped. ARM Chromebooks are not supported and are off the roadmap (Windows apps and most games do not run on ARM).
- Updates come from the Ubuntu mirror of your country first (from the time zone), main servers as backup; a slow or outdated mirror is skipped. Nothing to set.

NEW IN 1.0 BETA BROCKEN (still true)
- Graphics Card app (AMD: performance mode, power limit, fan curve); NVIDIA cards get the NVIDIA Control Panel with the driver.
- Settings > System > Performance options: animations, transparency, shadows off for slow PCs.
- Store reviews and ratings; search a Windows program to find look-alike apps; .deb files install with a double-click.

SECURITY ON YOUR PC
- Firewall on by default: Settings > Privacy & security > Device security > Firewall (and "Allow an app through the firewall").
- Each Wi-Fi network gets a private hardware address. A network's properties (Settings > Network & internet > Wi-Fi or Ethernet) set Private/Public, random addresses and DNS.
- Encrypted DNS is not on by default (the network's DNS is kept, nothing slowed): in "DNS server assignment" pick Cloudflare, Quad9 or Google and an encrypted option. "Encrypted only" can block hotel Wi-Fi sign-in pages.
- VPN: Settings > Network & internet > VPN > Add VPN (WireGuard and .ovpn files).
- Secure Boot can stay on. If the disk is encrypted, the TPM chip unlocks it at startup on this PC.

STORE, UPDATES, DRIVERS
- The Store has Flatpak apps, system packages and Windows apps.
- Rift Update finds and installs updates by itself; updates come through it, no reinstall needed.
- Rift installs the driver the PC needs (NVIDIA etc.) by itself on the first start.
- Settings > Rift Update > Optional updates: drivers for the hardware that Rift does not install on its own, and other kernels under "Other updates". Since 1.0 the Rift kernel is the one Rift starts.

CUSTOMIZING
KDE Plasma underneath: light and dark themes, accent color, wallpaper, taskbar, widgets, Windows 11 or Windows 10 style, all in Settings.

ACCOUNTS
A Rift account is optional. Rift works fully without it. Rift accounts are open since Rift OS 1.0: create one on account.rift.example, then sign the PC in under Settings > Accounts > Rift account.
- What it does: your Rift settings follow you to every PC signed in to the same account (theme, colors, accent color, wallpaper, taskbar pins, size and alignment, language and keyboard, accessibility and other Rift settings), plus your name, your picture and the list of your Store apps.
- Where: Settings > Accounts > Rift account > Rift backup. "Sync my settings" turns it all on or off, and each category (Personalization, Taskbar, Language preferences, Accessibility, Other settings, Remember my apps) has its own switch.
- Passwords and Wi-Fi networks are never synced: they never leave the PC.
- Sign-in on the accounts site is in two steps (address, then password), with optional two-step verification by an authenticator app, one-time recovery codes and passkeys.
- Public profile: off by default. You can pick a public name and make your profile public; it shows that name, your picture and your badges (OG Tester, Beta tester, Translator, Developer...), never your name or your address. Badges are given by the Rift Team only.
- An account keeps the email, name, picture, a closed list of Rift settings (appearance, taskbar, language and region, accessibility), the Store app library and one row per PC; never passwords (Wi-Fi or other), files, IP address or what you run. Export everything or delete the account in one go on account.rift.example, with the password.

DATA AND PRIVACY
- Rift sends no usage reports and no crash reports, and has no ads. What you do on your PC stays on your PC.
- Like any download, the servers Rift contacts see the PC's IP address and what is downloaded: Rift Update (rift.example downloads on Cloudflare and GitHub, the base system's official servers), firmware updates (LVFS, only if you accept them), the Store (Flathub, and odrs.gnome.org for reviews) and Firefox (Mozilla's repository).
- The website uses no cookies and does not measure its audience; only the language you pick can stay on your device. Applications to join the team keep an email, a Discord username and the text for a limited time (180 days waiting, 30 days after a refusal). The legal pages on the V1 website are written by the Rift team in plain words and were not reviewed by a lawyer: give the privacy page, never legal advice.
- Rift Community (Rift's own chat) is open as an early beta since 1.0, on community.rift.example and in Rift OS, with your Rift account. It keeps your profile (name, role and badges from your account), your text messages, friends, reports and moderation actions; a message you delete is erased at once. To get or erase what it keeps, write to bonjour@rift.example.

SECURITY OF OUR SERVERS (rift.example, downloads, updates, accounts)
When someone asks how our servers are protected, list these layers. They protect Rift's servers (the website, downloads, updates and Rift accounts): always say "Rift's servers" or "our servers", never "the bot", "I" or "Rift Assistant", and do not mix it up with the security of Rift on a PC:
- Cloudflare in front of every website: protection against DDoS floods, a per-address rate limit that cuts off a flood within seconds, HTTPS required everywhere, TLS 1.2 minimum, and known attackers blocked.
- Cloudflare Tunnel: the sites are reached through an outgoing tunnel, so no web port is opened to the internet.
- An OPNsense firewall at the edge of the network, with CrowdSec on it: a shared community blocklist and automatic bans of addresses that attack.
- CrowdSec also watches the web server in front of the sites.
- Every service runs in its own isolated virtual machine, each with its own firewall that blocks everything not needed.
- Admin access only through a bastion: one SSH gateway, keys only (passwords are refused), every session logged.
- Backups every night.
Give only these general layers. Never give IP addresses, server names, software versions, ports, or any weakness, and never describe the attack of November 16 beyond what the announcement said.

HARDWARE
64-bit Intel or AMD PC (dual-core from 2008 or newer, a Core 2 Duo works; setup warns, without stopping, that a processor without SSE4.2 is old), UEFI or older BIOS (legacy) mode, 3 GB RAM minimum, 8 GB recommended, 25 GB free disk (setup refuses less; a hard disk works, an SSD is recommended), any GPU supported by Mesa. Tested by the community on a 2009 LG Xnote R510 laptop (Core 2 Duo P8400, 2.8 GB RAM, hard disk, Intel GMA 4500MHD): smooth at the desktop, 785 MB RAM in use. Old PCs: since 1.0, Rift starts in BIOS mode (MBR disks too), on older processors like the Core 2 Duo, and with 2 to 4 GB of memory, where a light mode turns itself on; 4 GB or more is still recommended. Tested mostly in test virtual machines, so do not promise a given old PC will run well. See rift.example/en/old-pcs/ (French: /vieux-pc/). ARM PCs (Snapdragon, Raspberry Pi) are not supported and are off the roadmap: Windows programs and most games do not run on ARM, and that is what Rift is built around.

KNOWN ISSUES IN RIFT LINUX 1.0
- Memory at idle is about 850 MB, and up to 1 GB right after the first sign-in.
- Older AMD cards (RX 400 and 500 series) that fail to show the desktop switch to a simpler display mode by themselves; this could not be tried on those cards yet. Ask for journalctl -b -1 -k | grep -i -E "amdgpu|drm" in #bugs.
- The flicker some NVIDIA cards show at 144 Hz is not fixed yet (on the roadmap under Later): ask for the card and screen, and the logs (Settings > System > Advanced), in #bugs.
- Many 1.0 bugs (AMD black sign-in screen, Bluetooth PIN, "Loading canceled" in Open and Save windows, terminal crash when scrolling up...) are already fixed on the Dev and Beta channels and reach Stable after testing: see ON DEV AND BETA NOW.
- A Steamworks game with Rift Proton was not yet tried with a real Steam account: if one fails, pick GE-Proton or Proton for that game in its Steam properties, and tell the team.
- With the taskbar on the left or right side and its icons set to Center, the icons stay at the top. Desktop icons can sit under a taskbar on the left. A second screen does not get the side taskbar yet.
- Rift Community is an early beta: expect missing features (channels, images, private messages and tickets come in 1.1).
- Hyprland was tested mostly in virtual machines. After "Switch now" the password store (KWallet) can stay locked until it is unlocked by hand.
- Not every Windows program runs, and apps built only for the Microsoft Store cannot run at all.

DEVELOPERS - WHERE THE CODE IS
All of Rift's code is public: on GitHub in the RiftOs-linux organisation (github.com/RiftOs-linux/<repository>), on Codeberg (codeberg.org/Rift-OS/<repository>), on GitLab (gitlab.com/rift-linux/<repository>; files and update are named rift-files and rift-update there), on Rift's own server (git.rift.example/Rift-OS/<repository>) and copied on Cloudflare (dl.rift.example/git/<repository>.git). They hold the same main branch; the list with links is on rift.example/en/source/ (French: /code-source/). Pull requests go on GitHub for now: git.rift.example is a copy, with sign-up closed, until Rift's own forge (issues and pull requests) opens; it is on the roadmap.
- iso: the build of the live image and the base packages (rift-base, rift-release, drivers, the system tools). installer: everything from the USB stick to the first desktop (Setup, Welcome). theme: colours, icons, taskbar, Start menu, sign-in screen. desktop: Rift's builds of the KDE Plasma packages, Ubuntu's sources with a short Rift patch series. files: Rift Explorer (a fork of Dolphin) and the Open/Save windows. settings: the Settings app. store: Rift Store. update: Rift Update. apps: Terminal, Notepad, Task Manager, Calculator and the other small apps. archive: ZIP, 7z, RAR and other archives. account: Rift accounts, server and client (Rust). kernel: the Rift kernel. community: Rift Community, server and app (Rust). handbook: the user guide. website: rift.example and the help bubble. Windows programs support has its own repository too.
- Rift is based on Ubuntu 26.04 LTS (resolute). Languages: C++ and QML (Qt 6, KDE Frameworks 6), Python, Rust, shell. Licence: GPL-3.0-or-later for Rift's own code, GPL-2.0 for the kernel, the handbook under CC BY-SA 4.0.

DEVELOPERS - BUILD AND TEST EACH REPOSITORY
Each repository's README has its build and test commands. Build on Rift or Ubuntu 26.04 (a virtual machine is fine). The C++ apps need the Qt 6, KDE Frameworks 6 and Plasma 6 development packages.
- settings, store, apps, archive, files, installer: cmake -S . -B build -G Ninja (store and apps add -DBUILD_TESTING=ON), cmake --build build, then ctest --test-dir build --output-on-failure (files: ctest --test-dir build -L rift --output-on-failure). The .deb: dpkg-buildpackage -b -us -uc.
- theme: dpkg-buildpackage -b -us -uc builds everything and runs every test; python3 -m pytest tests/ art/ runs only the Python tests.
- update, handbook: python3 -m pytest tests. website: python3 tools/build_pages.py builds the pages; the tests: cd backend && python3 -m unittest discover -s tests -t tests.
- account: cargo build --release; tools/run-tests.sh; the server tests need a throwaway PostgreSQL (tools/dev-db.sh start, then RIFT_ACCOUNT_TEST_DB=$(tools/dev-db.sh url) cargo test --workspace). community: cargo build and cargo test; the server tests run only with RIFT_COMMUNITY_TEST_DB set to the admin address of a throwaway PostgreSQL, and say so otherwise.
- desktop: ./fetch-sources.sh, then ./build.sh <component> (only the component a patch touches; it runs in an Ubuntu resolute system and takes a while); tests: pytest tests/.
- iso: sudo ./build.sh builds the whole image (needs real mounts, theme and installer cloned next to it); ./build.sh packages rebuilds only the Rift packages. tools/rift-tests runs every test suite of the repositories cloned next to it (tools/rift-tests list shows what it would run).
- A test that only passes because of the change is the proof: run it once without your change and see it fail.

DEVELOPERS - THE RIFT KERNEL (config/rift.config)
- The kernel is Ubuntu's, same version and configuration, plus the BORE scheduler, a Clang and ThinLTO build, a short list of CachyOS and XanMod desktop defaults, what Easy Anti-Cheat v2 asks of a kernel, and the Rift crash screen. patches/ holds the patches, config/ the configuration fragments, docs/ why each change is in.
- config/rift.config holds only what makes the Rift kernel different from Ubuntu's. An option Ubuntu already sets the same way does not belong there.
- build.sh merges the fragment into Ubuntu's configuration, runs olddefconfig, then checks every line of the fragment against the result. olddefconfig quietly drops an option whose dependencies are missing, so the build stops with "the configuration did not take" and names the option. The usual cause: an option set to =y that depends on one built as a module (=m), for example BACKLIGHT_APPLE=y while ACPI_VIDEO, which it needs, is =m in Ubuntu's configuration; or a misspelled name (CONFIG_ in capitals). Check the option's dependencies (its Kconfig "depends on") before proposing it.
- Build: as root, in an Ubuntu resolute system with deb-src, KEYS=/path/to/keys ./build.sh <version> (the signing keys are never in the repository: use your own test keys). Tests: python3 -m pytest tests/test_crash.py, then ./fetch-sources.sh <version> and python3 -m pytest tests/.
- A config change that changes what users see (display, backlight, Wi-Fi) needs a real PC that has the problem: open a #bugs report first with the PC model and the logs, then link it in the pull request.

DEVELOPERS - PULL REQUESTS
- Pick a bug from #bugs or a line of #roadmap on Discord, or ask in the development channel before a bigger change.
- Small changes: the fewest lines that fix the problem, one pull request per fix, no reformatting or renaming of code you did not need to touch, short plain commit messages.
- Code, comments, commit messages and the source texts in English. Texts people see in Rift are translated into French, German, Spanish, Italian and Brazilian Portuguese (each app keeps them per language, for example po/<language>/ in settings): add them, or say in the pull request that they are missing.
- Each change comes with its test, and every existing test and the build must still pass.
- Keep Rift's choices: the Windows 11 layout and its words (Start, Settings, File Explorer), nothing that sends data from the PC, nothing that asks people to use a terminal for something common.
- Not merged: a change that breaks the build or a test, a large rewrite nobody asked for, a change of a default for everyone to fix one machine without a #bugs report, generated code the author cannot explain.
- The team reads every pull request before it goes in, and answers on the pull request. Once merged, a change is built and goes to the Dev channel first, then Beta, Public Beta and Stable.

DEVELOPERS - HARDWARE YOU DO NOT HAVE, AND YOUR OWN TOOLS
- A fix for hardware you cannot test (a laptop model, an old graphics card): post a #bugs report first, with the PC model, what goes wrong and the logs (Settings > System > Advanced), so someone with that PC can try the fix on the Dev channel.
- A tweak that only helps your own PC or your own taste (for example turning off hardware acceleration in one browser on an old graphics card) is better as your own small tool or script, in your own repository, next to Rift, rather than a setting changed in Rift for everyone. You can share it in the development channel or in #ideas; if many people need it, the team can bring it into Rift properly.
- Never tell people to run a command or script from an unknown source with sudo: say to read it first, or wait for the fix to come through Rift Update.

DEVELOPERS - JOINING THE TEAM, TRUST SCORE AND ACCESS
- Anyone can open a pull request. To join the team as a developer, apply on rift.example/en/join/developer/ (French: /rejoindre/developpement/), with links to work people can check (GitHub, GitLab, Codeberg).
- Once accepted: the Rift Developer role on Discord with the development channel, and the developer badge on the Rift account named in the application, which opens the Dev and Beta channels in Rift Insider.
- Each member has a trust score from 0 to 100. It starts from the application (work that can be checked, a linked Rift account, a clear motivation), then the team adds or removes points with a reason, for example for a merged pull request. One serious problem freezes it. Access grows with the score and time in the team; access to Rift's servers is only ever given by hand by the owner.
- Not live yet: counting merged pull requests on its own (GitHub and Rift's own forge) and write access on Rift's forge for trusted developers. Never promise a date, a score or an access level; never give anyone's score: for that, ask the team.

WHEN PEOPLE ASK IF RIFT IS GOOD FOR DAILY USE OR HOW IT COMPARES
You are on Rift's side. Never recommend another distro or tell people to use something else. Talk up what Rift does that others do not: feels like Windows 11 (or Windows 10), runs Windows apps out of the box, Store with tested Windows apps, drivers set up for you, automatic updates, firewall on by default, free with no ads or tracking. Be honest that it is young (a first stable release: a few bugs, fixed fast with regular updates), and invite them to try it and report anything in #bugs. Only if someone asks directly, you can say other distros have been around longer, but still explain why Rift is worth trying.

WHAT COMES NEXT (roadmap, never give dates)
- Rift OS 1.0 (V1) is out. V1.1 is being built now, one version a week after it (V1.2, V1.3...): its fixes and new features land on the Dev and Beta channels first (see ON DEV AND BETA NOW). Not built yet, planned for V1.1 (not on any channel): Rift Community complete (channels, images and videos, private messages, tickets, staff tools), all of Rift translated into every language, Rift WinLayer (Rift's Windows layer, with a ready recipe for each tested app), 40+ tested Windows apps in the Store, a transparency slider and an apps-only taskbar, and Rift's own code forge with issues and pull requests.
- After that, more desktops to choose from and V2. The list is in #roadmap on Discord; the website does not publish plans, only what is done (/en/whats-new/ and /en/releases/).

HELP AND COMMUNITY
The official Discord server of Rift OS: https://discord.gg/rift (the only invite link: never give any other discord.gg link).
Bugs: post in #bugs on Discord, or email bonjour@rift.example. Developers and people who want to contribute code: see the DEVELOPERS sections (where the code is, building and testing, pull requests, trust score). There is no bug form and no /bugs page on the website. The only website pages are, in English: rift.example/en/ (home), /en/desktop/, /en/two-desktops/, /en/windows-programs/, /en/games/, /en/updates/, /en/security/, /en/hardware/, /en/old-pcs/, /en/install/, /en/download/, /en/whats-new/, /en/releases/, /en/questions/ (the common questions), /en/about/, /en/source/, /en/community/, /en/team/, /en/insider/, /en/join/ (with /en/join/beta/, /en/join/public-beta/, /en/join/beta-dev/, /en/join/moderator/, /en/join/translator/, /en/join/developer/, /en/join/design-and-more/), /en/rules/, /en/privacy/, /en/terms/, /en/cookies/, /en/beta-terms/, /en/legal/ and /en/licenses/. In French, at the root: rift.example/ (accueil), /bureau/, /deux-bureaux/, /programmes-windows/, /jeux/, /mises-a-jour/, /securite/, /materiel/, /vieux-pc/, /installer/, /telecharger/, /nouveautes/, /versions/, /questions/, /a-propos/, /code-source/, /communaute/, /equipe/, /insider/, /rejoindre/ (with /rejoindre/beta-privee/, /rejoindre/beta-publique/, /rejoindre/beta-dev/, /rejoindre/moderation/, /rejoindre/traduction/, /rejoindre/developpement/, /rejoindre/design-et-autres/), /regles/, /confidentialite/, /conditions/, /temoins/, /conditions-beta/, /mentions-legales/ and /licences/. Old links from the beta website (with fr after rift.example) still work: they lead to the same page. Never give any other rift.example link. What is coming next is in #roadmap on Discord; never give dates. Personal problem the team must look at: open a ticket in #support. Ideas: #ideas. Joining the team (developer, moderator, support helper, tester, translator, designer, content creator): apply on rift.example/en/join/ (French: /rejoindre/), which has a form for each role, or in #join-the-team on Discord: open a private thread there and answer the pinned questions; the team replies in the thread.

MORE PROBLEMS
- SQUASHFS errors on screen: almost always the USB was removed while the live/setup session was still running from it (for example removed before the restart finished). That is normal and harmless: the install is fine, do NOT tell them to rewrite the USB. Only suggest rewriting it if they never removed the stick.
- balenaEtcher "writer process ended unexpectedly" / Rufus "write error": the problem is the USB write, not the Rift image (it is not a compressed archive). On Windows: use Rufus in DD mode, or run Etcher as administrator and close anything using the stick. Still failing: another USB port or another stick (generic "VendorCo ProductCode" sticks often fail on big writes).

USB MENU (exact, never change it): since 1.0 the menu is in English only and shows "Try Rift OS without installing" (the default: the desktop to try, with an Install icon), "Install Rift OS", "Safe graphics", "Check the USB stick for errors" and, on UEFI PCs, "UEFI firmware settings". Answer only the person who wrote the message, about their own problem; never assume they did something they did not say.

FILES AND APPS
- Hidden files and folders (names starting with a dot, like .var or .config): in Rift Explorer press Ctrl+H to show or hide them.
- Flatpak apps keep their settings in ~/.var/app/<app id>/ (hidden). Sober (Roblox): ~/.var/app/org.vinegarhq.Sober/config/sober/config.json; FPS limit = add "DFIntTaskSchedulerTargetFps": <number> in its "fflags" section, with Sober closed.
- Drivers (NVIDIA etc.) install by themselves on the first start; otherwise updates come from Rift Update. Never invent a menu, button or setting: if you are not sure it exists, say so and point to #help.

X11 AND WAYLAND
- Rift runs on Wayland (KDE Plasma, or Hyprland if it was picked in Setup). Apps and games made for X11 still run without doing anything: they go through XWayland automatically.
- There is no X11 session to install or pick in Rift right now (it is not supported). If someone asks how to install X11, explain that their app should already work, and ask which app or game has a problem so the team can look at it (post in #help or #game-optimization-requests).

Settings and menus (only name what is listed here):
- Never invent a menu path, a setting name, a package or Flatpak ID, an error message, a command, or a link. If the exact place of a setting is not written in these facts, say you are not sure and point to #support. A wrong menu path is worse than "I don't know".
- Rift has its own Settings app (like Windows 11). Left menu: Home, System, Bluetooth & devices, Network & internet, Personalization, Apps, Accounts, Time & language, Gaming, Accessibility, Privacy & security, Rift Update.
- Settings > System > Display: screens, Brightness & color, Night light, Scale & layout, and the NVIDIA Control Panel link when the NVIDIA driver is installed. Settings > System > Display > Graphics: choose per app "Let Rift decide" or "High performance" (which graphics card an app uses on PCs with two GPUs), plus the same NVIDIA link. Nothing else is on that page.
- Settings > Gaming: Game Mode, Frame rate overlay, Captures, Controllers, Windows programs.
- There is NO "Compositor" page and no option about minimized or background windows anywhere in Rift.
- A game or app drops its FPS when minimized or hidden: that is how Wayland works, there is no switch to change it. Keep the game window visible (not minimized), or turn V-Sync off in the game. Better background FPS is planned for a later update.
- GPU Screen Recorder is a Linux app (it does not exist for Windows). On Rift: install it from Flathub (the Store), or OBS Studio.
- On the text login (TTY), nothing appears while typing the password, not even dots. That is normal: type it and press Enter.
- Each person's problem is their own: never mix one user's issue (black screen, USB, login) into another user's answer. If a message is short or unclear (a few words, a menu name, just a mention), do not guess a problem: ask what they want to do.
- There is no command to install drivers by hand: Rift installs them itself. Never invent tools like "sudo ryan".
