# Build and release

One driver, `packaging/build.py`, on every platform, in two phases so a signed build is
possible. It replaced six PyInstaller specs, one per program and platform, each with its own
hand-kept list of hidden imports and its own copy of the version. It is a port of iLEAPP's
(abrignoni/iLEAPP#2298), by way of RLEAPP's, without the Unified Log parser. VLEAPP bundles
no executable of its own: the image readers in `scripts/vendor/` are Python, standard
library only, and ship as source with the rest of `scripts/`.

    python packaging/build.py exe               phase 1: dist/VLEAPP/ holding vleapp; on macOS also dist/VLEAPP.app
    python packaging/build.py exe --onefile     phase 1: dist/vleapp, a single file; no installer from this
    python packaging/build.py smoke             run what phase 1 built (xvfb-run on Linux)
    python packaging/build.py installer         phase 2: Windows dist/VLEAPP-Setup-<v>.exe, macOS dist/VLEAPP-<v>.dmg,
                                                Linux dist/VLEAPP-<v>.AppImage
    python packaging/build.py installer --sign-tool NAME
                                                Windows: Inno Setup signs the installer and the uninstaller
    python packaging/build.py linux-packages    Linux: dist/vleapp_<v>_<arch>.deb and dist/vleapp-<v>-1.<arch>.rpm
                                                around dist/VLEAPP/ (dpkg-deb, rpmbuild)
    python packaging/build.py all               both phases, unsigned; refuses --sign-tool and --onefile
    python packaging/build.py verify PATH ...   a signature is present and valid; --subject checks the signer

## One executable, the window or the command line

The spec builds `packaging/entrypoint.py`, not `vleapp.py` or `vleappGUI.py`, which stay the
way to run from source. The result is one executable, `vleapp`, and there is no `vleappGUI`
in a build. Started without arguments, as a double-click, the Start menu or the Finder
start it, it opens the window. Given arguments it is the command line, exactly as before,
so tools that run `vleapp -t fs -i ... -o ...` see no change. Where no window can open
(Linux with no display, as over SSH) it prints the command line's help.

It is a console program. On Windows its manifest asks for no console of its own
(`consoleAllocationPolicy` `detached`, added by `windows_manifest()` in `build.py`), so a
double-click opens only the window; started from a terminal it uses that terminal. Windows
reads that from 11 24H2 (build 26100) on. Older versions open a console, which
`hide_console="hide-early"` hides, except that a Windows Terminal window is at most
minimized. With no console Python sets `sys.stdout` and `sys.stderr` to `None`, so
`entrypoint.py` points them at the null device before anything else is imported. On macOS it
is the bundle's own executable, `VLEAPP.app/Contents/MacOS/vleapp`. `console=True` makes
PyInstaller mark the bundle `LSBackgroundOnly`, which leaves the window without a Dock icon
or menu bar, so the spec sets it back to false.

The bundle identifier is `org.leapps.VLEAPP`. It replaced `4n6.brigs.VLEAPP`, the earlier
GUI bundle's, so macOS treats the two as different apps: permissions granted to the old
one, Full Disk Access included, have to be granted again.

The Inno Setup `AppId` is VLEAPP's own GUID. The script was ported from RLEAPP's, and
Windows identifies an installed program by that GUID: a shared one makes installing one
LEAPP upgrade or uninstall another. A test holds it apart from iLEAPP's, ALEAPP's and
RLEAPP's.

`scripts/lavafuncs.py` records `leapp_mode` from the script name from source and, in a
build, from whether a `*leappGUI` module was loaded, which only the window's path does.
That file is shared across the LEAPPs; the check is the one iLEAPP carries.

## What goes into the bundle

Decided in `build.py`, which the spec loads, so it is tested without running PyInstaller
(`admin/test/scripts/test_packaging_build.py`, which also exec's the spec with PyInstaller
stubbed out).

- `scripts/`, `leapp_functions/`, `assets/` and `data/` ship as files, without
  `__pycache__`. The plugin loader reads the artifacts from `scripts/artifacts` as source,
  the report copies `scripts/_elements`, and the window loads its images from `assets/`.
  `leapp_functions` reads `data/leapp_config.json` (name, version, description) as soon as
  it is imported.
- **Every artifact module is also a hidden import**, so PyInstaller follows what they
  import. What it still cannot follow is a module imported by a name built at run time,
  and an artifact whose file name is not a valid module name.
- `compression.zstd` is named outright: `scripts/search_files.py` imports it by a name
  built at run time, and a zstd tar, SquashFS or UBIFS needs it. It exists from Python
  3.14, which the builds use.
- `PIL` and `leapp_functions` are collected whole, and the old specs' explicit list is
  kept: `bz2`, `gzip`, `tarfile` and `xml.etree.ElementTree`, standard library that only
  artifacts import and that PyInstaller pruned until a frozen run died on `xml.etree`.

## Signing goes between the phases

Sign `vleapp.exe` in `dist/VLEAPP/`, or codesign `dist/VLEAPP.app`, after phase 1 and
before phase 2, or the installer ships an unsigned executable inside a signed wrapper.
`all` refuses `--sign-tool` for exactly that reason. PyInstaller signs every macOS build
ad hoc; a Developer ID signature replaces that one. `verify` is the last step before
anything is uploaded.

On Windows, `release.yml` signs with Azure Artifact Signing, not with `--sign-tool`, in a
job of its own: Azure's signing action does not run on Windows on ARM, so one x64 job signs
the executables of both architectures. Windows releases ship only the single-file
`dist/vleapp.exe`, so that is the one file signed for each. VLEAPP
bundles no third-party executable, so nothing else would need signing.
Signing appends to the executable and the single file finds its archive by reading from its
end, so `check-windows` runs each signed file on its own architecture: `--version` and
`--selfcheck` have to answer as they did unsigned, and a run over an empty extraction has
to write a report. The whole `smoke` runs before signing only. `build.py installer
--sign-tool` still works on Windows for a local build; releases do not use it.

## What the driver guarantees

The version is read from `version` in `data/leapp_config.json` and passed
to the spec (the Windows version resource, the bundle's `Info.plist`) and to Inno Setup;
`installer.iss` refuses to compile without it. Windows and macOS take only numbers there,
so `2026.4.1-dev` becomes `2026.4.1` in those fields. `ONEFILE` reaches the spec through
`VLEAPP_ONEFILE`; the spec is never edited by a build. PyInstaller and dmgbuild are pinned
in `packaging/requirements-build.txt`, which phase 1 installs with `requirements.txt`.
Every artifact is asserted to exist after the step that makes it; an exit code is not
evidence. `--clean` removes `build/` and the driver's own output in `dist/`, never the rest
of `dist/`.

`dist/vleapp` and `dist/VLEAPP/` are the same path on a case-insensitive file system, the
default on macOS, and PyInstaller's `--noconfirm` deletes whatever is there. The driver
refuses to build one layout over the other; `--clean` is the explicit way.

## What `smoke` checks

`--version` against `data/leapp_config.json`; a run over an empty extraction, which loads
and runs every artifact and writes a report; a run over the NTFS raw fixture, whose log has
to show the walk; and `vleapp --selfcheck`, which takes the window's path, starts Tk, loads
the images from `assets/` and every artifact, then exits before drawing a window. The
self-check reports how many artifacts it loaded and `smoke` compares that with the count
from source, which is how a module missing from the build shows up. On Linux it also
starts `vleapp` with no arguments and no display, which must print the command line's
help. On macOS all of it runs against the `.app`, the layout that ships.

On Windows `smoke` also starts the build the way Explorer does, with
`packaging/windows_start.py` run by `pythonw.exe`: the parent has no console, and the build
is given no output handles. Within 180 seconds the build's own window has to open, stay open
and, on build 26100 or later, be alone: no terminal window, and no console for one to show.
Older versions ignore the manifest setting, so there `smoke` prints `SKIP` for the terminal
and checks only the window. The window that is shown transparent for a moment to measure the
screen, and hidden again while the program loads, does not count. `smoke` then closes the
window and ends only what it started: the helper, the build and the build's child are in one
Windows job, which ends with the helper. The other checks capture output, so none of them
can see either failure: without `give_output_somewhere_to_go()` no window opens, and without
the manifest setting the build has a console. That console is the steadier sign of the two:
on GitHub's `windows-latest` a terminal window opened for it, on `windows-11-arm` none was
seen. Terminals opened for other programs are not counted.

Measured on 2026-10-01, macOS arm64, Python 3.14.7, PyInstaller 6.22.3: phase 1 in 18 s
(the requirements already installed), `smoke` in 2 s, 103 artifacts loaded by the build
and from source, a 69 MB bundle and a 32 MB disk image.

## What is and is not wired up

Windows (x64 and ARM64): releases ship only a `--onefile` build, zipped alone as the
portable download so it keeps the name `vleapp.exe` that the docs and calling tools use.
There is no installer since 2026-10-10, as in RLEAPP: it was a second file to sign, as
well as the folder build inside it. The cost is that the single file unpacks itself to
`%TEMP%` on every start, so it is slower to start and blocked where AppLocker or WDAC
forbid running programs from `%TEMP%`; the footer sends those users to the source.
Rehearsals dispatched by hand are signed too; `test_builds.yml` signs nothing. The
portable zip used to hold the folder build, whose `_internal` directory confused users.
The Inno Setup script and `build.py installer` remain for local builds, the installer on
ARM64 installing only on ARM64. Unlike RLEAPP and iLEAPP, the ARM64 legs need no OpenSSL
step: nothing VLEAPP requires depends on `cryptography`, which publishes no win_arm64
wheels, and the leg built without it before this driver existed. macOS (Apple silicon and
Intel): `.app` and `.dmg`. The `.dmg` is
laid out by dmgbuild from `packaging/dmg_settings.py`: the app and an Applications link
either side of the arrow on `packaging/dmg_background.png`. The settings place the icons
for that 960x540 image, so a new background keeps its size and its arrow where it is.
VLEAPP's arrow is not where the other LEAPPs draw theirs: it sits 44 points further right
(88 pixels on the @2x image), centred at x=479, so the icons are at (304, 290) and
(654, 290) rather than the (260, 290) and (610, 290) of iLEAPP, ALEAPP and RLEAPP. A test
finds the arrow on the background and requires the two icons to straddle it, so copying
another LEAPP's settings, or moving the arrow again, fails there rather than on a Mac.
`dmg_background@2x.png` beside it, at exactly 1920x1080, is what a Retina screen shows:
dmgbuild finds it by name and joins the two into one TIFF with `tiffutil
-cathidpicheck`, which refuses a pair that is not exactly 1x and 2x. Without it the
background is scaled up and blurred on every Retina Mac. Export both from the source;
upscaling the 1x brings the blur back.
Linux (x64 and ARM64): the folder build and an AppImage, made by appimagetool 1.9.1 with the
type2 runtime 20251108, both pinned by digest in `build.py` and run with
`APPIMAGE_EXTRACT_AND_RUN` so the build machine needs no FUSE. The finished AppImage is run
once and has to report the version. Linux builds are made on Ubuntu 22.04 for its glibc
2.35. `test_builds.yml` builds and smoke-tests all six legs weekly, on dispatch, and on pull
requests that touch packaging.

`release.yml` runs the same steps when a `v*` tag is pushed, refuses a tag that is not
`v` + the `version` in `data/leapp_config.json`, names the assets `VLEAPP-<version>-<platform>-<arch>`
(portable.zip on Windows, .dmg on macOS, .AppImage, .deb and .rpm on Linux; no Linux .tar.gz), stages
them in `release-assets/` (never `assets/`, which holds the window's images), adds
`SHA256SUMS.txt`, and creates a **draft** release; publishing is a click. Dispatched by
hand, it builds the assets without creating a release. `.github/release-footer.md` is
appended to the notes. macOS is signed with a Developer ID, smoke-tested again as signed
(the hardened runtime is what breaks a frozen app), notarised and stapled when the
`MACOS_CERT_P12`, `MACOS_CERT_PASSWORD`, `MACOS_SIGN_IDENTITY`, `MACOS_TEAM_ID`,
`MACOS_NOTARY_KEY`, `MACOS_NOTARY_KEY_ID` and `MACOS_NOTARY_ISSUER_ID` secrets are set.
A tag refuses to publish without them, and the macOS legs check that first, before
building; a dispatched rehearsal builds unsigned. The footer tells users the disk images
are notarised, which holds only because of that refusal.

Windows is signed with the owner's Azure account: signing account `leappsigning`,
certificate profile `leapps-public`, publisher Alexis Brignoni. `sign-windows` signs in with
GitHub's own OpenID Connect token, so there is no stored key. Azure accepts only the subject
`repo:abrignoni/VLEAPP:environment:signing`, so renaming the repository or the environment
stops signing. The `signing` environment admits `main` and `v*` tags, and holds
`AZURE_CLIENT_ID`, `AZURE_TENANT_ID` and `AZURE_SUBSCRIPTION_ID`. `AZURE_SIGNING_ACCOUNT`,
`AZURE_SIGNING_ENDPOINT` and `AZURE_SIGNING_PROFILE` are repository variables, because a
job's `if` is read before its environment. A tag refuses to build without
`AZURE_SIGNING_ACCOUNT`, since the footer says Windows is signed. A rehearsal without it
leaves the zips as `unsigned-*`, and the release takes `assets-*` only. The release also needs
`check-windows` to have passed, so a failed signing never leaves a draft without Windows. To rehearse from
another branch, add the branch to the environment first and remove it afterwards.

Certificates last three days and Azure renews them by itself, so the timestamp is what
keeps a signature good, and `check-windows` fails a signature without one. The identity
behind them has to be renewed in the Azure portal before 13 December 2027.

Anyone with write access can push a `v*` tag, and so sign. The owner can restrict who
creates those tags with a ruleset, or require a reviewer on the `signing` environment.

Set the release version in `data/leapp_config.json` first, tag that commit, then bump to
the next `-dev`: the tag check compares the two.

These names replaced the per-program downloads (`vleappGUI-v*-Windows_x86_64.zip`,
`vleapp-v*-macOS_Apple_Silicon.zip`, `vleappGUI-v*-macOS_Mac_Intel.dmg`,
`vleapp-v*-Linux_x86_64.AppImage` and the like, up to v2026.4.1), which leapps.org links to. The footer
tells tools that launch VLEAPP what changed for them: the Windows zip holds one file and
there is no Windows installer, the macOS executable needs its folder, and `vleappGUI` is
gone. Keep that note while those names are new.

## Native Linux packages

`build.py linux-packages` wraps the folder build each Linux leg made, unchanged: it goes to
`/usr/lib/vleapp/`, `/usr/bin/vleapp` is a relative symlink, plus the AppImage's `.desktop`
entry, the icon and the licences. No Depends or Requires: the build carries its libraries,
and its glibc floor is stated in the footer and the README. A `-dev` version becomes `~dev`
in both.

This is ALEAPP's version (abrignoni/ALEAPP#1890), based on the packaging phases 9M2PJU
proposed. rpmbuild strips ELF files, makes a debuginfo package and scans for automatic
Requires and Provides by default. A CI build of ALEAPP on 2026-11-07 (abrignoni/ALEAPP#1885)
ran `brp-strip` over the bundle and listed bundled libraries such as `libX11.so.6` under
Provides. The spec turns all of that off (`AutoReqProv: no`, `debug_package`,
`__os_install_post`, `_build_id_links`), and `packaging/check_linux_packages.sh` fails a
`.rpm` that lists any `.so` under Provides.

In both workflows the packages are their own `linux-packages` job, fed the folder build as a
tar (an artifact zip drops the executable bit and the symlinks). The check script installs
the `.deb` on the Ubuntu 22.04 runner with apt and the `.rpm` with dnf in a Fedora 45
container pinned by digest, requires `vleapp --version` to match, runs `vleapp --selfcheck`
under `xvfb-run` and requires it to load as many artifacts as the folder build's own
self-check, and removes both. The dnf install gets three tries of at most six minutes each, gives up on a download
slower than 64 KiB/s for a minute, and names packages, never paths, so dnf does not fetch
Fedora's large file lists: on 19 December 2026 a slow mirror held three x64 runs in dnf
until the job's 30-minute limit, where a normal install takes about a minute. In `release.yml` the release job needs
`linux-packages` but runs when only `build` succeeded and the run was not cancelled, with
a warning. The steps that hand the folder build over may fail without failing `build`, so
a packaging failure leaves the two files out and never stops a release; the upload runs
only when the tar step succeeded. `build_deb()` and `build_rpm()` write to a `.partial`
file and swap it in once complete, so a failed rebuild leaves the previous package.
