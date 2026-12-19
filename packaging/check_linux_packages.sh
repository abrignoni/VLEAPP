#!/usr/bin/env bash
# Install the native Linux packages the way a user would and run what they installed.
#
#   bash packaging/check_linux_packages.sh <version>
#
# <version> is the version in data/leapp_config.json (2026.4.6-dev), which is
# what `vleapp --version` must print. Run on an Ubuntu GitHub runner after
# `build.py linux-packages`, from the repository root: the .deb is installed on the runner
# with apt, and the .rpm with dnf inside a Fedora container, because a package can build
# cleanly and still not start once installed. Both are removed again afterwards.
set -euo pipefail

VERSION="${1:?usage: check_linux_packages.sh <version>}"
WANT="VLEAPP $VERSION"

shopt -s nullglob
debs=(dist/vleapp_*.deb)
rpms=(dist/vleapp-*.rpm)
if [ "${#debs[@]}" -ne 1 ] || [ "${#rpms[@]}" -ne 1 ]; then
  echo "::error::expected one .deb and one .rpm in dist/, found ${#debs[@]} and ${#rpms[@]}"
  exit 1
fi
DEB="${debs[0]}"
RPM="${rpms[0]}"

echo "==> $DEB"
dpkg-deb --info "$DEB"
tmp="$(mktemp -d)"
dpkg-deb --extract "$DEB" "$tmp"
desktop-file-validate "$tmp/usr/share/applications/vleapp.desktop"
rm -rf "$tmp"

sudo apt-get install -y -q "./$DEB" </dev/null
got="$(vleapp --version)"
[ "$(readlink -f "$(command -v vleapp)")" = /usr/lib/vleapp/vleapp ] || {
  echo "::error::vleapp on PATH is not /usr/lib/vleapp/vleapp"; exit 1; }
if [ "$got" != "$WANT" ]; then
  echo "::error::the installed .deb reports '$got', expected '$WANT'"
  exit 1
fi
# --selfcheck loads the window and every artifact, which --version never touches.
xvfb-run -a vleapp --selfcheck </dev/null
echo "==> the installed .deb reports '$got' and passes its self-check"
sudo apt-get remove -y -q vleapp </dev/null
if [ -e /usr/lib/vleapp ] || [ -e /usr/bin/vleapp ]; then
  echo "::error::removing the .deb left files behind"
  exit 1
fi

echo "==> $RPM"
rpm -qip "$RPM"
# The bundled libraries must not be advertised to dnf as provided by this package.
if rpm -qp --provides "$RPM" | grep -F '.so'; then
  echo "::error::the .rpm lists shared libraries under Provides"
  exit 1
fi
docker run --rm -v "$PWD/dist:/pkgs:ro" -e WANT="$WANT" -e RPM="$(basename "$RPM")" \
  fedora:45@sha256:a7d72ba2745b100a3351087472e5ee7b2450af7cf331e7673007e3817612839c bash -euo pipefail -c '
    cat /etc/fedora-release
    # The bare image has no fonts, which Tk needs for --selfcheck; a Fedora desktop has them.
    dnf install -y -q /usr/bin/xvfb-run fontconfig dejavu-sans-fonts "/pkgs/$RPM"
    got="$(vleapp --version)"
    if [ "$got" != "$WANT" ]; then
      echo "::error::the installed .rpm reports [$got], expected [$WANT]"
      exit 1
    fi
    xvfb-run -a vleapp --selfcheck
    echo "==> the installed .rpm reports [$got] and passes its self-check"
    dnf remove -y -q vleapp
    if [ -e /usr/lib/vleapp ] || [ -e /usr/bin/vleapp ]; then
      echo "::error::removing the .rpm left files behind"
      exit 1
    fi
  ' </dev/null
