#!/bin/sh
# make install: put everything under $1 (DESTDIR); debian/rules runs it for the package.
set -e
D=$1
install -Dm755 cursorzoo-pet                 "$D/usr/bin/cursorzoo-pet"
install -Dm755 packaging/cursorzoo           "$D/usr/bin/cursorzoo"
install -Dm755 packaging/cursorzoo-shortcuts "$D/usr/bin/cursorzoo-shortcuts"
# one launcher per shortcut, from the SHORTCUTS list in cursorzoo-shortcuts
mkdir -p "$D/usr/share/applications"
sed -n '/^SHORTCUTS="/,/"$/p' packaging/cursorzoo-shortcuts | sed 's/^SHORTCUTS="//; s/"$//' |
while IFS='|' read -r id label key gkey cmd; do
  printf '[Desktop Entry]\nType=Application\nName=%s\nExec=%s\nIcon=applications-games\nNoDisplay=true\n' \
    "$label" "$cmd" > "$D/usr/share/applications/cursorzoo-$id.desktop"
done
chmod 644 "$D"/usr/share/applications/*
install -Dm644 -t "$D/usr/share/gnome-shell/extensions/cursorzoo@cursorzoo.org" packaging/gnome-extension/*
install -Dm644 -t "$D/usr/share/gnome-shell/extensions/cursorzoo-legacy@cursorzoo.org" packaging/gnome-extension-legacy/*
install -Dm644 README                        "$D/usr/share/doc/cursorzoo/README"
