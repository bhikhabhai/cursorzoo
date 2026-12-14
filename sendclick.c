/* Test helper: send mouse events straight to a window, without moving the real pointer.
 *   sendclick <window>               left click (press + release)
 *   sendclick <window> <dx> <dy>     drag from the window's centre by (dx, dy) and drop
 */
#include <X11/Xlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static Display *d;
static Window w;

static void send(int type, long mask, int x, int y)
{
    XEvent e = {0};

    e.type = type;
    e.xbutton.window = w;
    e.xbutton.button = Button1;
    e.xbutton.x_root = x;
    e.xbutton.y_root = y;
    XSendEvent(d, w, False, mask, &e);
    XFlush(d);
    usleep(30000);
}

int main(int argc, char **argv)
{
    Window r, child;
    int x, y, i, dx, dy;
    unsigned int ww, wh, bw, depth;

    if (!(d = XOpenDisplay(NULL)) || (argc != 2 && argc != 4)) {
	fprintf(stderr, "usage: sendclick <window> [<dx> <dy>]\n");
	return 1;
    }
    w = strtoul(argv[1], NULL, 0);
    XGetGeometry(d, w, &r, &x, &y, &ww, &wh, &bw, &depth);
    XTranslateCoordinates(d, w, r, ww / 2, wh / 2, &x, &y, &child);
    dx = argc == 4 ? atoi(argv[2]) : 0;
    dy = argc == 4 ? atoi(argv[3]) : 0;
    send(ButtonPress, ButtonPressMask, x, y);
    for (i = 1; argc == 4 && i <= 10; i++)	/* MotionNotify shares XButtonEvent's layout */
	send(MotionNotify, Button1MotionMask, x + dx * i / 10, y + dy * i / 10);
    send(ButtonRelease, ButtonReleaseMask, x + dx, y + dy);
    XCloseDisplay(d);
    return 0;
}
