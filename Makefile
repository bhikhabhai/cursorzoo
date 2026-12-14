# Build the pet program; make install puts everything under DESTDIR (debian/ uses it).
CFLAGS ?= -O2
CFLAGS += -Wall -Wextra

cursorzoo-pet: cursorzoo.c bitmaps/*/*.include
	$(CC) $(CPPFLAGS) $(CFLAGS) cursorzoo.c $$(pkg-config --cflags --libs gio-2.0) -lX11 -lXext -lXi -lm $(LDFLAGS) -o cursorzoo-pet

install: cursorzoo-pet
	sh packaging/install.sh "$(DESTDIR)"

clean:
	rm -f cursorzoo-pet sendclick

.PHONY: install clean
