/*
 * cursorzoo-pet - animals that chase the mouse pointer around an X11 screen.
 *
 * Public domain.
 *
 * Each pet is one process with one small shaped window. Every tick
 * (TICK_USEC) it looks where the pointer is (CalcDxDy), moves a step
 * towards it and picks a pose from a little state machine (NekoThinkDraw):
 * walk, stop, wash, scratch, yawn, sleep, and wake up when the pointer moves.
 *
 * Besides chasing the pointer:
 *  - many animals: bitmaps per animal, all listed in the Animals[] table;
 *  - several pets at once that keep out of each other's way (pet windows
 *    carry the _CURSORZOO_PET property so they can find each other);
 *  - click a pet and it runs away; drag it and drop it and it naps there;
 *  - on GNOME Wayland the pointer comes from our GNOME Shell extension;
 *  - the snake game: the snake is drawn, not a bitmap; a click anywhere
 *    lays an egg, the snake eats it and grows.
 */

#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <X11/cursorfont.h>
#include <X11/extensions/shape.h>
#include <X11/extensions/XInput2.h>
#include <gio/gio.h>

#include <math.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <unistd.h>


/* ------------------------------------------------------------------------ */
/* Bitmaps                                                                   */
/* ------------------------------------------------------------------------ */

/*
 * Every animal has the same 32 poses, 32x32 pixels each, plus a mask (which
 * pixels belong to the pet). Pose <p> of animal <a> is p_<a>_bits and
 * p_<a>_mask_bits (the cat has no _<a>: mati2_bits). Cursors are 16x16.
 * The cat and dog are hand drawn; the others come from the gen_*.py scripts.
 */
#include "bitmaps/neko/neko.include"		/* + mouse cursor */
#include "bitmaps/dog/dog.include"		/* + bone cursor */
#include "bitmaps/kingfisher/kingfisher.include"	/* + fish cursor */
#include "bitmaps/kangaroo/kangaroo.include"	/* + boomerang cursor */
#include "bitmaps/elephant/elephant.include"	/* + peanut cursor */
#include "bitmaps/birds/birds.include"		/* 9 birds + seed cursor */
#include "bitmaps/snake/snake.include"		/* egg cursor only */

#define BITMAP_WIDTH	32
#define BITMAP_HEIGHT	32

/* The poses, in the order of the bitmap lists below (and gen_*.py). */
enum {
    POSE_MATI2, POSE_JARE2, POSE_KAKI1, POSE_KAKI2, POSE_MATI3,
    POSE_SLEEP1, POSE_SLEEP2, POSE_AWAKE,
    POSE_UP1, POSE_UP2, POSE_DOWN1, POSE_DOWN2,
    POSE_LEFT1, POSE_LEFT2, POSE_RIGHT1, POSE_RIGHT2,
    POSE_UPLEFT1, POSE_UPLEFT2, POSE_UPRIGHT1, POSE_UPRIGHT2,
    POSE_DWLEFT1, POSE_DWLEFT2, POSE_DWRIGHT1, POSE_DWRIGHT2,
    POSE_UTOGI1, POSE_UTOGI2, POSE_DTOGI1, POSE_DTOGI2,
    POSE_LTOGI1, POSE_LTOGI2, POSE_RTOGI1, POSE_RTOGI2,
    NUM_POSES
};

/* All 32 poses (or masks) of the animal whose names end in s. */
#define B(p, s)	(const char *)p##s##_bits
#define M(p, s)	(const char *)p##s##_mask_bits
#define POSE_LIST(X, s) { \
    X(mati2, s), X(jare2, s), X(kaki1, s), X(kaki2, s), X(mati3, s), \
    X(sleep1, s), X(sleep2, s), X(awake, s), \
    X(up1, s), X(up2, s), X(down1, s), X(down2, s), \
    X(left1, s), X(left2, s), X(right1, s), X(right2, s), \
    X(upleft1, s), X(upleft2, s), X(upright1, s), X(upright2, s), \
    X(dwleft1, s), X(dwleft2, s), X(dwright1, s), X(dwright2, s), \
    X(utogi1, s), X(utogi2, s), X(dtogi1, s), X(dtogi2, s), \
    X(ltogi1, s), X(ltogi2, s), X(rtogi1, s), X(rtogi2, s) }
#define CURSOR(c) (const char *)c##_cursor_bits, (const char *)c##_cursor_mask_bits, \
    c##_cursor_width, c##_cursor_height, c##_cursor_x_hot, c##_cursor_y_hot

typedef struct {
    const char	*name;		/* also its command line option: -name */
    int		speed;		/* px per tick */
    const char	*cursor, *cursor_mask;
    int		cursor_width, cursor_height, cursor_x_hot, cursor_y_hot;
    const char	*fg, *bg;	/* default colours; NULL = black on white */
    const char	*bits[NUM_POSES], *masks[NUM_POSES];	/* NULL: drawn instead */
} Animal;

/* An animal whose bitmaps are p_<name>_bits. */
#define ANIMAL(name, speed, cursor, fg, bg) \
    { #name, speed, CURSOR(cursor), fg, bg, POSE_LIST(B, _##name), POSE_LIST(M, _##name) }

/*
 * Speeds follow each animal's real top speed, scaled so the cat (~48 km/h)
 * keeps 13 px per tick: dog ~32, kingfisher ~40, kangaroo
 * ~70, elephant ~25, snake ~16 km/h.
 */
static const Animal Animals[] = {
    ANIMAL(neko, 13, mouse, NULL, NULL),
    ANIMAL(dog, 9, bone, NULL, NULL),
    ANIMAL(kingfisher, 11, fish, "#1e6ed2", "#f08c28"),
    ANIMAL(kangaroo, 19, boomerang, "#8b5a2b", "#e9c896"),
    ANIMAL(elephant, 7, peanut, "#6e6e78", "#bebec8"),
    /* the birds from bitmaps/birds/gen_birds.py (it prints these lines) */
    ANIMAL(sparrow, 11, seed, "#7b4a22", "#e6d3b0"),
    ANIMAL(parrot, 19, seed, "#21a03c", "#e02828"),
    ANIMAL(crow, 13, seed, "#1e1e24", "#8c8c96"),
    ANIMAL(pigeon, 19, seed, "#6c7490", "#4fb08a"),
    ANIMAL(owl, 17, mouse, "#6b4524", "#f0dcb0"),
    ANIMAL(peacock, 5, seed, "#1450c8", "#2fa84f"),
    ANIMAL(woodpecker, 7, seed, "#1c1c1c", "#d42020"),
    ANIMAL(flamingo, 15, fish, "#f07898", "#2a2a2a"),
    ANIMAL(penguin, 4, fish, "#1e1e2a", "#f6f6f6"),
    /* drawn by DrawSnake, so no bitmaps */
    { "snake", 4, CURSOR(egg), "#2e8b37", "#e8d44d", { NULL }, { NULL } },
};
#define NUM_ANIMALS	(int)(sizeof(Animals) / sizeof(Animals[0]))

/* ------------------------------------------------------------------------ */
/* States and timing                                                         */
/* ------------------------------------------------------------------------ */

/* What the pet is doing (Japanese names). */
enum {
    NEKO_STOP,		/* standing still */
    NEKO_JARE,		/* washing its face */
    NEKO_KAKI,		/* scratching its head */
    NEKO_AKUBI,		/* yawning */
    NEKO_SLEEP,		/* asleep */
    NEKO_AWAKE,		/* just woke up */
    NEKO_U_MOVE, NEKO_D_MOVE, NEKO_L_MOVE, NEKO_R_MOVE,		/* walking */
    NEKO_UL_MOVE, NEKO_UR_MOVE, NEKO_DL_MOVE, NEKO_DR_MOVE,
    NEKO_U_TOGI, NEKO_D_TOGI, NEKO_L_TOGI, NEKO_R_TOGI	/* scratching a screen edge */
};

/* The two poses each state alternates between. */
static const int StatePoses[][2] = {
    [NEKO_STOP]    = { POSE_MATI2, POSE_MATI2 },
    [NEKO_JARE]    = { POSE_JARE2, POSE_MATI2 },
    [NEKO_KAKI]    = { POSE_KAKI1, POSE_KAKI2 },
    [NEKO_AKUBI]   = { POSE_MATI3, POSE_MATI3 },
    [NEKO_SLEEP]   = { POSE_SLEEP1, POSE_SLEEP2 },
    [NEKO_AWAKE]   = { POSE_AWAKE, POSE_AWAKE },
    [NEKO_U_MOVE]  = { POSE_UP1, POSE_UP2 },
    [NEKO_D_MOVE]  = { POSE_DOWN1, POSE_DOWN2 },
    [NEKO_L_MOVE]  = { POSE_LEFT1, POSE_LEFT2 },
    [NEKO_R_MOVE]  = { POSE_RIGHT1, POSE_RIGHT2 },
    [NEKO_UL_MOVE] = { POSE_UPLEFT1, POSE_UPLEFT2 },
    [NEKO_UR_MOVE] = { POSE_UPRIGHT1, POSE_UPRIGHT2 },
    [NEKO_DL_MOVE] = { POSE_DWLEFT1, POSE_DWLEFT2 },
    [NEKO_DR_MOVE] = { POSE_DWRIGHT1, POSE_DWRIGHT2 },
    [NEKO_U_TOGI]  = { POSE_UTOGI1, POSE_UTOGI2 },
    [NEKO_D_TOGI]  = { POSE_DTOGI1, POSE_DTOGI2 },
    [NEKO_L_TOGI]  = { POSE_LTOGI1, POSE_LTOGI2 },
    [NEKO_R_TOGI]  = { POSE_RTOGI1, POSE_RTOGI2 },
};

/* How long (in state counts, one per 2 ticks) each state lasts. */
#define NEKO_STOP_TIME		4
#define NEKO_JARE_TIME		10
#define NEKO_KAKI_TIME		4
#define NEKO_AKUBI_TIME		6
#define NEKO_AWAKE_TIME		3
#define NEKO_TOGI_TIME		10
#define MAX_TICK		9999	/* the tick counter wraps here (odd) */

#define TICK_USEC		125000L	/* 8 ticks a second */
#define IDLE_SPACE		6	/* pointer moves under this (px) don't wake it */
#define RAISE_WAIT		16	/* ticks between raising ourselves on top */

#define FLEE_TICKS	16	/* how long a clicked pet runs away */
#define FLEE_SPEEDUP	3	/* ... at 3x its normal speed */
#define DRAG_START	4	/* px the pointer must move before a press is a drag */

/* ------------------------------------------------------------------------ */
/* Options (command line, or X resources: CursorZoo*speed: 10)               */
/* ------------------------------------------------------------------------ */

#define NOT_SET		(-1)

static char	*ProgramName;
static char	*ClassName = "CursorZoo";
static char	*DisplayName = NULL;	/* -display */
static char	*Foreground = NULL;	/* -fg */
static char	*Background = NULL;	/* -bg */
static long	IntervalTime = 0;	/* -time: usec per tick */
static double	NekoSpeed = 0;		/* -speed: px per tick */
static int	IdleSpace = 0;		/* -idle */
static int	NekoMoyou = NOT_SET;	/* which animal: index into Animals */
static int	NoShape = NOT_SET;	/* -noshape: square windows */
static int	ReverseVideo = NOT_SET;	/* -rv */
static int	ToWindow = NOT_SET;	/* -towindow / -toname: chase a window */
static int	ToFocus = NOT_SET;	/* -tofocus: run along the focused window */
static char	*WindowName = NULL;	/* -name: our window's name */
static char	*TargetName = NULL;	/* -toname */
static int	XOffset, YOffset;	/* -position: where to sit relative to the pointer */
static Bool	Synchronous = False;	/* -debug */
static int	RestoredCursor = 0;	/* -cursor: root cursor to leave behind */

/* ------------------------------------------------------------------------ */
/* State                                                                     */
/* ------------------------------------------------------------------------ */

static Display	*theDisplay;
static int	theScreen;
static unsigned int theDepth;
static Window	theRoot;
static Window	theWindow;		/* the pet */
static Window	theTarget = None;	/* the window we chase (-towindow, -tofocus) */
static Cursor	theCursor;		/* the root cursor: mouse, bone, fish ... */
static unsigned int WindowWidth, WindowHeight;	/* of the screen */
static XColor	theForegroundColor, theBackgroundColor;
static Atom	PetAtom;		/* _CURSORZOO_PET: marks every pet window */

static Pixmap	PosePixmap[NUM_POSES], PoseMask[NUM_POSES];
static GC	PoseGC[NUM_POSES];	/* fills the window with the pose */

static Bool	DontMapped = True;	/* our window isn't shown yet */
static int	NekoTickCount;		/* ticks in this state */
static int	NekoStateCount;		/* ... counted every other tick */
static int	NekoState;
static int	NekoX, NekoY;		/* our window's top left */
static int	NekoMoveDx, NekoMoveDy;	/* this tick's step */
static int	NekoLastX, NekoLastY, NekoLastPose = -1;	/* last drawn */
static int	MouseX, MouseY;		/* where we are heading */
static int	PrevMouseX, PrevMouseY;	/* ... last tick */
static Window	PrevTarget = None;
static int	RaiseWindowDelay;
static double	SinPiPer8, SinPiPer8Times3;	/* direction sector borders */

static volatile sig_atomic_t QuitRequested;	/* set by SIGINT/TERM/QUIT */

static int	FleeTicks;		/* > 0: running away from the pointer */
static Bool	Pressed, Dragging;	/* button held on us / being carried */
static Bool	Parked;			/* dropped somewhere: stay, don't chase */
static int	PressX, PressY, GrabDX, GrabDY;	/* where the press happened */

static Bool	IsSnake;		/* we are the snake: drawn, not bitmaps */

static void	WaylandPointer(int *x, int *y);
static void	InitSnakeGame(void);
static void	DrawSnake(int x, int y);

/* ------------------------------------------------------------------------ */
/* Setup                                                                     */
/* ------------------------------------------------------------------------ */

/* Pixmap, mask and GC for every pose of our animal. */
static void
MakePoses(void)
{
    const Animal *a = &Animals[NekoMoyou];
    XGCValues	v;
    int		i;

    if (a->bits[0] == NULL) return;		/* drawn, not bitmaps */
    v.function = GXcopy;
    v.foreground = theForegroundColor.pixel;
    v.background = theBackgroundColor.pixel;
    v.fill_style = FillTiled;
    v.ts_x_origin = v.ts_y_origin = 0;
    for (i = 0; i < NUM_POSES; i++) {
	PosePixmap[i] = XCreatePixmapFromBitmapData(theDisplay, theRoot,
	    (char *)a->bits[i], BITMAP_WIDTH, BITMAP_HEIGHT,
	    theForegroundColor.pixel, theBackgroundColor.pixel, theDepth);
	PoseMask[i] = XCreateBitmapFromData(theDisplay, theRoot,
	    a->masks[i], BITMAP_WIDTH, BITMAP_HEIGHT);
	v.tile = PosePixmap[i];
	PoseGC[i] = XCreateGC(theDisplay, theWindow, GCFunction | GCForeground
	    | GCBackground | GCTile | GCTileStipXOrigin | GCTileStipYOrigin
	    | GCFillStyle, &v);
    }
}

/* An X resource for us (cursorzoo-pet.speed) or our class (CursorZoo.speed). */
static char *
NekoGetDefault(const char *resource)
{
    char *value = XGetDefault(theDisplay, ProgramName, resource);

    return value ? value : XGetDefault(theDisplay, ClassName, resource);
}

static Bool
IsTrue(const char *s)
{
    return strcmp(s, "true") == 0;
}

/* Options not given on the command line: X resources, then defaults. */
static void
GetResources(void)
{
    char	*r;
    int		i;

    if (!Foreground) Foreground = NekoGetDefault("foreground");
    if (!Background) Background = NekoGetDefault("background");
    if (!IntervalTime && (r = NekoGetDefault("time"))) IntervalTime = atol(r);
    if (!NekoSpeed && (r = NekoGetDefault("speed"))) NekoSpeed = atoi(r);
    if (!IdleSpace && (r = NekoGetDefault("idle"))) IdleSpace = atoi(r);
    if (NekoMoyou == NOT_SET)
	for (i = 0; i < NUM_ANIMALS; i++)
	    if ((r = NekoGetDefault(Animals[i].name)) && IsTrue(r)) NekoMoyou = i;
    if (NoShape == NOT_SET && (r = NekoGetDefault("noshape"))) NoShape = IsTrue(r);
    if (ReverseVideo == NOT_SET && (r = NekoGetDefault("reverse"))) ReverseVideo = IsTrue(r);

    if (NekoMoyou == NOT_SET) NekoMoyou = 0;		/* the cat */
    if (!Foreground) Foreground = Animals[NekoMoyou].fg ? (char *)Animals[NekoMoyou].fg : "black";
    if (!Background) Background = Animals[NekoMoyou].bg ? (char *)Animals[NekoMoyou].bg : "white";
    if (!IntervalTime) IntervalTime = TICK_USEC;
    if (!NekoSpeed) NekoSpeed = Animals[NekoMoyou].speed;
    if (!IdleSpace) IdleSpace = IDLE_SPACE;
    if (NoShape == NOT_SET) NoShape = False;
    if (ReverseVideo == NOT_SET) ReverseVideo = False;
    if (ToWindow == NOT_SET) ToWindow = False;
    if (ToFocus == NOT_SET) ToFocus = False;
}

/* The root window cursor: what the animal chases (mouse, bone, fish ...). */
static void
MakeMouseCursor(void)
{
    const Animal *a = &Animals[NekoMoyou];
    Pixmap src = XCreateBitmapFromData(theDisplay, theRoot, a->cursor,
				       a->cursor_width, a->cursor_height);
    Pixmap mask = XCreateBitmapFromData(theDisplay, theRoot, a->cursor_mask,
					a->cursor_width, a->cursor_height);

    theCursor = XCreatePixmapCursor(theDisplay, src, mask, &theBackgroundColor,
				    &theForegroundColor, a->cursor_x_hot, a->cursor_y_hot);
    XFreePixmap(theDisplay, src);
    XFreePixmap(theDisplay, mask);
}

static void
AllocColor(const char *name, XColor *color)
{
    XColor exact;

    if (!XAllocNamedColor(theDisplay, DefaultColormap(theDisplay, theScreen),
			  name, color, &exact)) {
	fprintf(stderr, "%s: Can't allocate colour \"%s\".\n", ProgramName, name);
	exit(1);
    }
}

static void
SetupColors(void)
{
    if (theDepth == 1) {		/* monochrome */
	Foreground = "black";
	Background = "white";
    }
    if (ReverseVideo) {
	char *t = Foreground;

	Foreground = Background;
	Background = t;
    }
    AllocColor(Foreground, &theForegroundColor);
    AllocColor(Background, &theBackgroundColor);
}

/* -towindow: let the user click the window to chase (from xlib's dsimple.c). */
static Window
SelectWindow(void)
{
    XEvent	event;
    Window	target = None;
    int		buttons = 0;

    if (XGrabPointer(theDisplay, theRoot, False, ButtonPressMask | ButtonReleaseMask,
		     GrabModeSync, GrabModeAsync, theRoot, theCursor,
		     CurrentTime) != GrabSuccess) {
	fprintf(stderr, "%s: Can't grab the mouse.\n", ProgramName);
	exit(1);
    }
    while (target == None || buttons != 0) {	/* until all buttons are up */
	XAllowEvents(theDisplay, SyncPointer, CurrentTime);
	XWindowEvent(theDisplay, theRoot, ButtonPressMask | ButtonReleaseMask, &event);
	if (event.type == ButtonPress) {
	    if (target == None)
		target = event.xbutton.subwindow ? event.xbutton.subwindow : theRoot;
	    buttons++;
	} else if (buttons > 0) {
	    buttons--;
	}
    }
    XUngrabPointer(theDisplay, CurrentTime);
    return target;
}

/* -toname: the first window called name, top or below it (from dsimple.c). */
static Window
WindowWithName(Window top, const char *name)
{
    Window	*children, dummy, w = None;
    unsigned int n, i;
    char	*wname;

    if (XFetchName(theDisplay, top, &wname)) {
	int match = strcmp(wname, name) == 0;

	XFree(wname);
	if (match) return top;
    }
    if (!XQueryTree(theDisplay, top, &dummy, &dummy, &children, &n)) return None;
    for (i = 0; i < n && w == None; i++)
	w = WindowWithName(children[i], name);
    if (children) XFree(children);
    return w;
}

/* The top level window (child of the root) that w belongs to, or None. */
static Window
TopLevel(Window w)
{
    Window	root, parent, *children;
    unsigned int n;

    for (;;) {
	if (!XQueryTree(theDisplay, w, &root, &parent, &children, &n)) return None;
	if (children) XFree(children);
	if (parent == root) return w;
	w = parent;
    }
}

/* Connect, find out what to chase, create our window. */
static void
InitScreen(void)
{
    XSetWindowAttributes a;
    Window	r;
    int		x, y, ev, err;
    unsigned int bw;
    long	pid = (long)getpid();

    if ((theDisplay = XOpenDisplay(DisplayName)) == NULL) {
	fprintf(stderr, "%s: Can't open display %s.\n", ProgramName, XDisplayName(DisplayName));
	exit(1);
    }
    GetResources();
    if (Synchronous) XSynchronize(theDisplay, True);
    if (!NoShape && !XShapeQueryExtension(theDisplay, &ev, &err)) {
	fprintf(stderr, "%s: no shape extension, pets will be square.\n", ProgramName);
	NoShape = True;
    }
    theScreen = DefaultScreen(theDisplay);
    theRoot = RootWindow(theDisplay, theScreen);
    XGetGeometry(theDisplay, theRoot, &r, &x, &y, &WindowWidth, &WindowHeight, &bw, &theDepth);
    SetupColors();
    MakeMouseCursor();

    if (ToWindow && theTarget == None) {
	if (TargetName) {
	    theTarget = WindowWithName(theRoot, TargetName);
	    if (theTarget == None) {
		fprintf(stderr, "%s: No window with name '%s' exists.\n", ProgramName, TargetName);
		exit(1);
	    }
	} else {
	    theTarget = SelectWindow();
	    if (theTarget == theRoot) {		/* clicked the desktop: chase the pointer */
		theTarget = None;
		ToWindow = False;
	    }
	}
	if (theTarget != None && (theTarget = TopLevel(theTarget)) == None) {
	    fprintf(stderr, "%s: Target Lost.\n", ProgramName);
	    exit(1);
	}
    }

    a.background_pixel = theBackgroundColor.pixel;
    a.cursor = theCursor;
    a.override_redirect = True;		/* no window manager frame */
    if (!ToWindow) XChangeWindowAttributes(theDisplay, theRoot, CWCursor, &a);
    theWindow = XCreateWindow(theDisplay, theRoot, 0, 0, BITMAP_WIDTH, BITMAP_HEIGHT,
			      0, theDepth, InputOutput, CopyFromParent,
			      CWBackPixel | CWCursor | CWOverrideRedirect, &a);
    XStoreName(theDisplay, theWindow, WindowName ? WindowName : ProgramName);
    PetAtom = XInternAtom(theDisplay, "_CURSORZOO_PET", False);
    XChangeProperty(theDisplay, theWindow, PetAtom, XA_CARDINAL, 32,
		    PropModeReplace, (unsigned char *)&pid, 1);
    MakePoses();
    InitSnakeGame();
    XSelectInput(theDisplay, theWindow, ExposureMask | VisibilityChangeMask | KeyPressMask
		 | ButtonPressMask | ButtonReleaseMask | Button1MotionMask);
    XFlush(theDisplay);
}

/* Give the root window its cursor back, tidy up and exit. */
static void
Quit(void)
{
    XSetWindowAttributes a;
    int		i;

    a.cursor = None;
    if (RestoredCursor >= XC_X_cursor && RestoredCursor < XC_num_glyphs)
	a.cursor = XCreateFontCursor(theDisplay, RestoredCursor);
    XChangeWindowAttributes(theDisplay, theRoot, CWCursor, &a);
    for (i = 0; i < NUM_POSES && PoseGC[i]; i++) {
	XFreePixmap(theDisplay, PosePixmap[i]);
	XFreePixmap(theDisplay, PoseMask[i]);
	XFreeGC(theDisplay, PoseGC[i]);
    }
    XFreeCursor(theDisplay, theCursor);
    XCloseDisplay(theDisplay);
    exit(0);
}

/* ------------------------------------------------------------------------ */
/* Ticks, states, drawing                                                    */
/* ------------------------------------------------------------------------ */

/* Wait for the next tick (SIGALRM from the interval timer). */
static void
Interval(void)
{
    pause();
    if (RaiseWindowDelay > 0) RaiseWindowDelay--;
}

static void
TickCount(void)
{
    if (++NekoTickCount >= MAX_TICK) NekoTickCount = 0;
    if (NekoTickCount % 2 == 0 && NekoStateCount < MAX_TICK) NekoStateCount++;
}

static void
SetNekoState(int state)
{
    NekoTickCount = 0;
    NekoStateCount = 0;
    NekoState = state;
}

/* Show pose at (x, y); only talks to the X server when something changed. */
static void
DrawNeko(int x, int y, int pose)
{
    if (IsSnake) {
	DrawSnake(x, y);
	return;
    }
    if (x != NekoLastX || y != NekoLastY || pose != NekoLastPose) {
	XMoveWindow(theDisplay, theWindow, x, y);
	if (!NoShape)
	    XShapeCombineMask(theDisplay, theWindow, ShapeBounding, 0, 0, PoseMask[pose], ShapeSet);
	if (DontMapped) {
	    XMapWindow(theDisplay, theWindow);
	    DontMapped = False;
	}
	XFillRectangle(theDisplay, theWindow, PoseGC[pose], 0, 0, BITMAP_WIDTH, BITMAP_HEIGHT);
    }
    XFlush(theDisplay);
    NekoLastX = x;
    NekoLastY = y;
    NekoLastPose = pose;
}

/* Expose: draw the last pose again. */
static void
RedrawNeko(void)
{
    if (IsSnake)
	DrawSnake(NekoLastX, NekoLastY);
    else if (NekoLastPose >= 0)
	XFillRectangle(theDisplay, theWindow, PoseGC[NekoLastPose], 0, 0, BITMAP_WIDTH, BITMAP_HEIGHT);
    XFlush(theDisplay);
}

/* Walking state for the step (NekoMoveDx, NekoMoveDy): one of 8 directions. */
static void
NekoDirection(void)
{
    int		state;
    double	sin_theta;

    if (NekoMoveDx == 0 && NekoMoveDy == 0) {
	state = NEKO_STOP;
    } else {
	sin_theta = -NekoMoveDy / hypot(NekoMoveDx, NekoMoveDy);	/* y grows down */
	if (sin_theta > SinPiPer8Times3)
	    state = NEKO_U_MOVE;
	else if (sin_theta > SinPiPer8)
	    state = NekoMoveDx > 0 ? NEKO_UR_MOVE : NEKO_UL_MOVE;
	else if (sin_theta > -SinPiPer8)
	    state = NekoMoveDx > 0 ? NEKO_R_MOVE : NEKO_L_MOVE;
	else if (sin_theta > -SinPiPer8Times3)
	    state = NekoMoveDx > 0 ? NEKO_DR_MOVE : NEKO_DL_MOVE;
	else
	    state = NEKO_D_MOVE;
    }
    if (NekoState != state) SetNekoState(state);
}

/* Keep us on the screen; True if we were pushed back in. */
static Bool
IsWindowOver(void)
{
    Bool over = False;

    if (NekoY <= 0) {
	NekoY = 0;
	over = True;
    } else if (NekoY >= (int)WindowHeight - BITMAP_HEIGHT) {
	NekoY = WindowHeight - BITMAP_HEIGHT;
	over = True;
    }
    if (NekoX <= 0) {
	NekoX = 0;
	over = True;
    } else if (NekoX >= (int)WindowWidth - BITMAP_WIDTH) {
	NekoX = WindowWidth - BITMAP_WIDTH;
	over = True;
    }
    return over;
}

static Bool
IsNekoDontMove(void)
{
    return NekoX == NekoLastX && NekoY == NekoLastY;
}

/* Time to wake up: we were clicked, or what we chase moved. */
static Bool
IsNekoMoveStart(void)
{
    if (FleeTicks > 0) return True;
    if (Parked || Pressed) return False;
    return abs(PrevMouseX - MouseX) > IdleSpace || abs(PrevMouseY - MouseY) > IdleSpace
	|| PrevTarget != theTarget;
}

/* ------------------------------------------------------------------------ */
/* Keeping out of each other's way                                           */
/* ------------------------------------------------------------------------ */

/*
 * Every pet window carries the _CURSORZOO_PET property. Each tick a pet reads the
 * others' positions and won't step onto one of them: it sidesteps, or waits.
 */
#define PET_GAP		34	/* closer than this on both axes = touching */
#define PET_MAX		64
#define PET_SCAN_TICKS	8	/* list the other pets again every 8 ticks */
#define STALL_TICKS	24	/* 3 s getting no closer to our spot: rest there */

static Window	PetWin[PET_MAX];
static int	PetX[PET_MAX], PetY[PET_MAX];	/* now */
static int	PetNX[PET_MAX], PetNY[PET_MAX];	/* guessed for next tick */
static Bool	PetSeen[PET_MAX];
static int	NumPets, PetScanCount;
static Bool	PetBlocked;	/* no free step this tick: wait in place */
static double	NekoDist;	/* distance to our spot this tick */
static double	BestDist = 1e9;	/* closest we got to it */
static int	StallTicks;

/* Find the other pets' windows. */
static void
ScanPets(void)
{
    Window	r, p, *kids = NULL;
    unsigned int n, i;

    NumPets = 0;
    if (!XQueryTree(theDisplay, theRoot, &r, &p, &kids, &n)) return;
    for (i = 0; i < n && NumPets < PET_MAX; i++) {
	Atom		type = None;
	int		fmt;
	unsigned long	nitems, after;
	unsigned char	*data = NULL;

	if (kids[i] == theWindow) continue;
	if (XGetWindowProperty(theDisplay, kids[i], PetAtom, 0, 1, False, AnyPropertyType,
			       &type, &fmt, &nitems, &after, &data) == Success && type != None) {
	    PetSeen[NumPets] = False;
	    PetWin[NumPets++] = kids[i];
	}
	if (data) XFree(data);
    }
    if (kids) XFree(kids);
}

/* Where the other pets are now, and where they will be next tick. */
static void
UpdatePets(void)
{
    int i;

    if (PetScanCount-- <= 0) {
	ScanPets();
	PetScanCount = PET_SCAN_TICKS;
    }
    for (i = 0; i < NumPets; i++) {
	Window		r;
	int		x, y;
	unsigned int	w, h, bw, d;

	if (!XGetGeometry(theDisplay, PetWin[i], &r, &x, &y, &w, &h, &bw, &d)) {
	    PetSeen[i] = False;		/* gone; dropped at the next scan */
	    PetX[i] = PetNX[i] = PetY[i] = PetNY[i] = -10000;
	    continue;
	}
	PetNX[i] = PetSeen[i] ? 2 * x - PetX[i] : x;	/* it keeps going the same way */
	PetNY[i] = PetSeen[i] ? 2 * y - PetY[i] : y;
	PetX[i] = x;
	PetY[i] = y;
	PetSeen[i] = True;
    }
}

/* Would stepping by (dx, dy) put us onto the pet at (px, py), getting closer? */
static Bool
StepHits(int dx, int dy, int px, int py)
{
    int nx = NekoX + dx - px, ny = NekoY + dy - py;
    int ox = NekoX - px, oy = NekoY - py;

    if (abs(nx) >= PET_GAP || abs(ny) >= PET_GAP) return False;
    return nx * nx + ny * ny <= ox * ox + oy * oy;	/* moving apart is fine */
}

static Bool
PetStepOK(int dx, int dy)
{
    int i;

    for (i = 0; i < NumPets; i++) {
	/* Already on top of this one: only check we don't go closer, or
	 * two stacked pets could never leave (each blocks the other). */
	if (abs(NekoX - PetX[i]) < PET_GAP && abs(NekoY - PetY[i]) < PET_GAP) {
	    int ox = NekoX - PetX[i], oy = NekoY - PetY[i];
	    int nx = ox + dx, ny = oy + dy;

	    if (nx * nx + ny * ny < ox * ox + oy * oy) return False;
	    continue;
	}
	/* the half step too, so a long (fleeing) step can't jump over a pet */
	if (StepHits(dx, dy, PetX[i], PetY[i]) || StepHits(dx, dy, PetNX[i], PetNY[i])
	    || StepHits(dx / 2, dy / 2, PetX[i], PetY[i])) return False;
    }
    return True;
}

/* Resting on top of another pet: slide away from it a little each tick. */
static void
SeparatePets(void)
{
    int i;

    for (i = 0; i < NumPets; i++) {
	int ox = NekoX - PetX[i], oy = NekoY - PetY[i];

	if (abs(ox) >= PET_GAP || abs(oy) >= PET_GAP) continue;
	if (ox == 0 && oy == 0)			/* exactly stacked: split by id */
	    ox = theWindow < PetWin[i] ? 1 : -1;
	if (abs(ox) >= abs(oy))			/* the shorter way apart */
	    NekoX += ox > 0 ? 3 : -3;
	else
	    NekoY += oy > 0 ? 3 : -3;
	IsWindowOver();
	return;
    }
}

/* Replace (NekoMoveDx, NekoMoveDy) by the first free direction near it. */
static void
AvoidPets(double dist_sq)		/* squared distance to where we're going */
{
    static const double Turn[] = { 0, 0.785, -0.785, 1.571, -1.571, 2.356, -2.356 };
    double	dx = NekoMoveDx, dy = NekoMoveDy;	/* 0, +-45, +-90, +-135 deg */
    int		i;

    PetBlocked = False;
    if (IsSnake) return;		/* the snake slides over pets: eggs lie under them */
    if (NumPets == 0 || (NekoMoveDx == 0 && NekoMoveDy == 0)) return;
    for (i = 0; i < (int)(sizeof(Turn) / sizeof(Turn[0])); i++) {
	int tx = (int)lround(dx * cos(Turn[i]) - dy * sin(Turn[i]));
	int ty = (int)lround(dx * sin(Turn[i]) + dy * cos(Turn[i]));

	if ((tx || ty) && PetStepOK(tx, ty)) {
	    NekoMoveDx = tx;
	    NekoMoveDy = ty;
	    return;
	}
    }
    NekoMoveDx = NekoMoveDy = 0;
    /* Boxed in near our spot (someone sits on it): just rest here. */
    PetBlocked = dist_sq > (double)(BITMAP_WIDTH * BITMAP_WIDTH * 2);
}

/*
 * On Wayland, X11 programs only see the pointer while it is over an X window.
 * The cursorzoo-pet GNOME Shell extension tells us where it really is.
 */
static GVariant *
ShellCall(const char *method, const char *type)	/* NULL: not on Wayland, or no extension */
{
    static GDBusConnection *bus;
    static Bool	tried;

    if (!tried) {
	tried = True;
	if (getenv("WAYLAND_DISPLAY"))
	    bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    }
    if (!bus) return NULL;
    return g_dbus_connection_call_sync(bus, "org.cursorzoo.Pointer", "/org/cursorzoo/Pointer",
	"org.cursorzoo.Pointer", method, NULL, G_VARIANT_TYPE(type),
	G_DBUS_CALL_FLAGS_NO_AUTO_START, 100, NULL, NULL);
}

static void
WaylandPointer(int *x, int *y)
{
    GVariant	*r = ShellCall("Get", "(ii)");

    if (r) {			/* no extension: keep the X11 answer */
	g_variant_get(r, "(ii)", x, y);
	g_variant_unref(r);
    }
}

/* ------------------------------------------------------------------------ */
/* The snake game                                                            */
/* ------------------------------------------------------------------------ */

/*
 * A left click anywhere lays an egg there; the snake goes for the nearest egg,
 * eats every egg it touches and gets longer and a little fatter each time.
 * The snake is drawn, not a bitmap: its head on our pet window, turned the way
 * it goes, and its body in a second window, laid along the way the head went
 * and slithering in a wave fixed to the ground.
 * Clicks come as XInput2 raw events, which X sends for every click on the
 * screen (on Wayland only for clicks on X11 windows, so there the GNOME Shell
 * extension counts them: WaylandClicks).
 */
#define EGG_MAX		16
#define EGG_SIZE	16
#define TRAIL_MAX	1024	/* where the head has been, >= 2 px apart */
#define SNAKE_W		(6.0 + (Eaten < 8 ? Eaten : 8))		/* px wide: 6 .. 14 */
#define SNAKE_LEN	(60.0 + 12 * (Eaten < 40 ? Eaten : 40))	/* px long: 60 .. 540 */

static int	XiOpcode;
static Window	EggWin[EGG_MAX];
static int	EggX[EGG_MAX], EggY[EGG_MAX], NumEggs;	/* egg centres */
static int	Eaten;
static Window	BodyWin;
static GC	Mask0, Mask1, Yellow;	/* for 1-bit shape masks; yellow on windows */
static double	TrailX[TRAIL_MAX], TrailY[TRAIL_MAX];
static int	TrailHead, TrailLen;	/* ring buffer, newest at TrailHead */
static double	Travel;			/* how far the head has gone in all */
static double	Heading;		/* radians, 0 = right (y grows down) */

static void
TrailPush(double x, double y)
{
    if (TrailLen > 0)
	Travel += hypot(x - TrailX[TrailHead], y - TrailY[TrailHead]);
    TrailHead = (TrailHead + 1) % TRAIL_MAX;
    TrailX[TrailHead] = x;
    TrailY[TrailHead] = y;
    if (TrailLen < TRAIL_MAX) TrailLen++;
}

/* For the snake: drawing tools, the body window, and clicks from everywhere. */
static void
InitSnakeGame(void)
{
    XIEventMask		m;
    unsigned char	bits[XIMaskLen(XI_LASTEVENT)] = { 0 };
    int			ev, err, major = 2, minor = 0;
    XSetWindowAttributes a;
    Pixmap		p;

    if (Animals[NekoMoyou].bits[0] != NULL) return;
    IsSnake = True;
    p = XCreatePixmap(theDisplay, theRoot, 1, 1, 1);
    Mask0 = XCreateGC(theDisplay, p, 0, NULL);
    Mask1 = XCreateGC(theDisplay, p, 0, NULL);
    XSetForeground(theDisplay, Mask0, 0);
    XSetForeground(theDisplay, Mask1, 1);
    XFreePixmap(theDisplay, p);
    Yellow = XCreateGC(theDisplay, theWindow, 0, NULL);
    XSetForeground(theDisplay, Yellow, theBackgroundColor.pixel);
    XSetWindowBackground(theDisplay, theWindow, theForegroundColor.pixel);
    a.override_redirect = True;
    a.background_pixel = theForegroundColor.pixel;
    BodyWin = XCreateWindow(theDisplay, theRoot, 0, 0, 1, 1, 0, theDepth, InputOutput,
			    CopyFromParent, CWOverrideRedirect | CWBackPixel, &a);
    /* clicks go through the body to whatever is under it */
    XShapeCombineRectangles(theDisplay, BodyWin, ShapeInput, 0, 0, NULL, 0, ShapeSet, Unsorted);

    if (!XQueryExtension(theDisplay, "XInputExtension", &XiOpcode, &ev, &err)
	|| XIQueryVersion(theDisplay, &major, &minor) != Success) {
	fprintf(stderr, "%s: no XInput2, the snake can't see clicks.\n", ProgramName);
	return;
    }
    XISetMask(bits, XI_RawButtonPress);
    m.deviceid = XIAllMasterDevices;
    m.mask_len = sizeof(bits);
    m.mask = bits;
    XISelectEvents(theDisplay, theRoot, &m, 1);
}

static void LayEgg(void);

/*
 * Wayland sends X11 programs only the clicks on X11 windows (our pets), so the
 * extension counts left presses everywhere: an egg for each new one. True
 * while it answers; older extensions don't, and XInput2 does what it can.
 */
static Bool	ShellClicks;

static void
WaylandClicks(void)
{
    static guint32	last;
    static Bool	seen;
    guint32	n;
    GVariant	*r = ShellCall("Presses", "(u)");

    if (!(ShellClicks = r != NULL)) return;
    g_variant_get(r, "(u)", &n);
    g_variant_unref(r);
    if (seen && n != last) LayEgg();
    last = n;
    seen = True;
}

/* A click: an egg where the pointer is. */
static void
LayEgg(void)
{
    XSetWindowAttributes a;
    Window		r, c;
    int			x, y, wx, wy;
    unsigned int	mask;
    Pixmap		shape;

    /* ponytail: raw events carry no position, so this is where the pointer is
     * when we get to the event (up to a tick later); a fast flick right after
     * the click lands the egg a bit off. Wake on X events instead of only the
     * timer if that matters. */
    XQueryPointer(theDisplay, theRoot, &r, &c, &x, &y, &wx, &wy, &mask);
    WaylandPointer(&x, &y);
    if (NumEggs >= EGG_MAX) return;
    /* the head stays on screen, so an egg at the very edge (a click in a top
     * panel) would be out of reach: move it in to where the head can get */
    x = x < BITMAP_WIDTH / 2 ? BITMAP_WIDTH / 2
      : x > (int)WindowWidth - BITMAP_WIDTH / 2 ? (int)WindowWidth - BITMAP_WIDTH / 2 : x;
    y = y < BITMAP_HEIGHT / 2 ? BITMAP_HEIGHT / 2
      : y > (int)WindowHeight - BITMAP_HEIGHT / 2 ? (int)WindowHeight - BITMAP_HEIGHT / 2 : y;
    if (x >= NekoX && x < NekoX + BITMAP_WIDTH		/* a click on the snake itself */
	&& y >= NekoY && y < NekoY + BITMAP_HEIGHT) return;
    a.override_redirect = True;
    a.background_pixmap = XCreatePixmapFromBitmapData(theDisplay, theRoot,
	(char *)egg_cursor_bits, EGG_SIZE, EGG_SIZE, theForegroundColor.pixel,
	theBackgroundColor.pixel, theDepth);
    EggWin[NumEggs] = XCreateWindow(theDisplay, theRoot, x - EGG_SIZE / 2, y - EGG_SIZE / 2,
	EGG_SIZE, EGG_SIZE, 0, theDepth, InputOutput, CopyFromParent,
	CWOverrideRedirect | CWBackPixmap, &a);
    XFreePixmap(theDisplay, a.background_pixmap);
    shape = XCreateBitmapFromData(theDisplay, theRoot, (char *)egg_cursor_mask_bits,
				  EGG_SIZE, EGG_SIZE);
    XShapeCombineMask(theDisplay, EggWin[NumEggs], ShapeBounding, 0, 0, shape, ShapeSet);
    XFreePixmap(theDisplay, shape);
    XShapeCombineRectangles(theDisplay, EggWin[NumEggs], ShapeInput, 0, 0, NULL, 0,
			    ShapeSet, Unsorted);	/* clicks go through the egg */
    XMapWindow(theDisplay, EggWin[NumEggs]);
    XRaiseWindow(theDisplay, theWindow);		/* the snake stays on top */
    EggX[NumEggs] = x;
    EggY[NumEggs++] = y;
    Parked = False;			/* dropped somewhere: go and eat it */
}

/* Eat every egg under the snake's head. */
static void
EatEggs(void)
{
    int i, cx = NekoX + BITMAP_WIDTH / 2, cy = NekoY + BITMAP_HEIGHT / 2;

    for (i = 0; i < NumEggs; i++)
	if (abs(EggX[i] - cx) < BITMAP_WIDTH / 3 && abs(EggY[i] - cy) < BITMAP_HEIGHT / 3) {
	    XDestroyWindow(theDisplay, EggWin[i]);
	    NumEggs--;				/* the last egg takes its place */
	    EggWin[i] = EggWin[NumEggs];
	    EggX[i] = EggX[NumEggs];
	    EggY[i--] = EggY[NumEggs];
	    Eaten++;
	}
}

/* The body: points every 2 px along the trail, joined by thick round lines
 * (so sharp turns can't break it), full width, thin at the tail. */
static void
DrawBody(double cx, double cy, double w, double len)
{
    static double bx[TRAIL_MAX], by[TRAIL_MAX], px[TRAIL_MAX], py[TRAIL_MAX], pr[TRAIL_MAX];
    double	x = cx, y = cy, want = 0, walked = 0;
    int		n = 0, k, i, minx = 1 << 30, miny = 1 << 30, maxx = -(1 << 30), maxy = -(1 << 30);
    Pixmap	m;

    for (k = 0; k < TrailLen && want <= len; k++) {	/* points on the trail */
	int t = (TrailHead - k + TRAIL_MAX) % TRAIL_MAX;
	double dx = TrailX[t] - x, dy = TrailY[t] - y, sl = hypot(dx, dy);

	for (; sl > 0 && walked + sl >= want && want <= len; want += 2, n++) {
	    bx[n] = x + (want - walked) / sl * dx;
	    by[n] = y + (want - walked) / sl * dy;
	}
	walked += sl;
	x = TrailX[t];
	y = TrailY[t];
    }
    if (n < 2) return;
    for (i = 0; i < n; i++) {				/* wiggle them sideways */
	int a = i < 4 ? 0 : i - 4, b = i + 4 >= n ? n - 1 : i + 4;	/* direction over 16 px */
	double dx = bx[b] - bx[a], dy = by[b] - by[a], dl = hypot(dx, dy), s = 2.0 * i;
	/* the wave sits still on the ground; none at the neck */
	double off = 0.7 * w * sin(2 * M_PI * (Travel - s) / (7 * w)) * (s < 3 * w ? s / (3 * w) : 1);
	double r = w / 2 * (s < 0.55 * len ? 1 : (len - s) / (0.45 * len));

	if (dl < 0.01) dl = 1, dx = 0, dy = 0;
	px[i] = bx[i] - dy / dl * off;
	py[i] = by[i] + dx / dl * off;
	pr[i] = r < 1 ? 1 : r;
	if (px[i] - pr[i] < minx) minx = px[i] - pr[i];
	if (py[i] - pr[i] < miny) miny = py[i] - pr[i];
	if (px[i] + pr[i] > maxx) maxx = px[i] + pr[i] + 1;
	if (py[i] + pr[i] > maxy) maxy = py[i] + pr[i] + 1;
    }
    minx -= 2; miny -= 2; maxx += 2; maxy += 2;
    m = XCreatePixmap(theDisplay, theRoot, maxx - minx, maxy - miny, 1);
    XFillRectangle(theDisplay, m, Mask0, 0, 0, maxx - minx, maxy - miny);
    for (i = 1; i < n; i++) {
	XSetLineAttributes(theDisplay, Mask1, (int)(2 * pr[i] + 0.5), LineSolid, CapRound, JoinRound);
	XDrawLine(theDisplay, m, Mask1, px[i - 1] - minx, py[i - 1] - miny, px[i] - minx, py[i] - miny);
    }
    XSetLineAttributes(theDisplay, Mask1, 0, LineSolid, CapButt, JoinMiter);	/* back for the head */
    XMoveResizeWindow(theDisplay, BodyWin, minx, miny, maxx - minx, maxy - miny);
    XShapeCombineMask(theDisplay, BodyWin, ShapeBounding, 0, 0, m, ShapeSet);
    XFreePixmap(theDisplay, m);
    XMapWindow(theDisplay, BodyWin);
    XClearWindow(theDisplay, BodyWin);
    for (i = (int)(w / 2) | 1; i < n * 0.85; i += 4)	/* yellow spots down the back */
	XFillArc(theDisplay, BodyWin, Yellow, px[i] - pr[i] * 0.45 - minx,
		 py[i] - pr[i] * 0.45 - miny, pr[i] * 0.9, pr[i] * 0.9, 0, 360 * 64);
}

/* The head on our window, centred, pointing along Heading. */
static void
DrawHead(double w)
{
    double	c = cos(Heading), s = sin(Heading), rx = 0.6 * w + 2.5, ry = 0.5 * w + 1.5;
    double	hx = BITMAP_WIDTH / 2 + 1.5 * c, hy = BITMAP_HEIGHT / 2 + 1.5 * s;
    double	er = w / 7 < 1 ? 1 : w / 7;		/* eye radius */
    double	tx = hx + rx * c, ty = hy + rx * s;	/* tongue root */
    double	fx = tx + 4 * c, fy = ty + 4 * s;	/* ... where it forks */
    XPoint	head[24], tongue[5] = {
	{ tx, ty }, { fx, fy }, { fx + 2 * c - 1.5 * s, fy + 2 * s + 1.5 * c },
	{ fx, fy }, { fx + 2 * c + 1.5 * s, fy + 2 * s - 1.5 * c } };
    Pixmap	m;
    int		i;

    for (i = 0; i < 24; i++) {			/* an ellipse, turned */
	double t = 2 * M_PI * i / 24, ex = rx * cos(t), ey = ry * sin(t);

	head[i].x = hx + ex * c - ey * s;
	head[i].y = hy + ex * s + ey * c;
    }
    m = XCreatePixmap(theDisplay, theRoot, BITMAP_WIDTH, BITMAP_HEIGHT, 1);
    XFillRectangle(theDisplay, m, Mask0, 0, 0, BITMAP_WIDTH, BITMAP_HEIGHT);
    XFillPolygon(theDisplay, m, Mask1, head, 24, Convex, CoordModeOrigin);
    if ((NekoTickCount & 7) < 2 && NekoState != NEKO_SLEEP)	/* flick the tongue */
	XDrawLines(theDisplay, m, Mask1, tongue, 5, CoordModeOrigin);
    XShapeCombineMask(theDisplay, theWindow, ShapeBounding, 0, 0, m, ShapeSet);
    XFreePixmap(theDisplay, m);
    XClearWindow(theDisplay, theWindow);
    XDrawLines(theDisplay, theWindow, Yellow, tongue, 5, CoordModeOrigin);
    if (NekoState != NEKO_SLEEP)			/* asleep: eyes shut */
	for (i = -1; i <= 1; i += 2)
	    XFillArc(theDisplay, theWindow, Yellow,
		     hx + 0.35 * rx * c - i * 0.55 * ry * s - er,
		     hy + 0.35 * rx * s + i * 0.55 * ry * c - er, 2 * er, 2 * er, 0, 360 * 64);
}

/* DrawNeko for the snake: head at (x, y), body behind it. */
static void
DrawSnake(int x, int y)
{
    double	cx = x + BITMAP_WIDTH / 2, cy = y + BITMAP_HEIGHT / 2;
    int		i;

    if (TrailLen == 0)				/* start stretched out, facing right */
	for (i = 40; i >= 0; i--) TrailPush(cx - 2 * i, cy);
    if (hypot(cx - TrailX[TrailHead], cy - TrailY[TrailHead]) >= 2) {
	Heading = atan2(cy - TrailY[TrailHead], cx - TrailX[TrailHead]);
	TrailPush(cx, cy);
    }
    XMoveWindow(theDisplay, theWindow, x, y);
    DrawBody(cx, cy, SNAKE_W, SNAKE_LEN);
    DrawHead(SNAKE_W);
    if (DontMapped) {
	XMapWindow(theDisplay, theWindow);
	DontMapped = False;
    }
    XFlush(theDisplay);
    NekoLastX = x;
    NekoLastY = y;
}

/* ------------------------------------------------------------------------ */
/* Thinking                                                                  */
/* ------------------------------------------------------------------------ */

/* -tofocus: theTarget = the top level window that has the keyboard focus. */
static void
FollowFocus(void)
{
    int revert;

    XGetInputFocus(theDisplay, &theTarget, &revert);
    if (theTarget == theRoot || theTarget == PointerRoot || theTarget == None)
	theTarget = None;
    else
	theTarget = TopLevel(theTarget);
}

/*
 * Decide this tick's step (NekoMoveDx, NekoMoveDy): towards the pointer (or
 * the egg, or the target window), away from it when fleeing, around other
 * pets. Our bottom middle ends up on (MouseX, MouseY).
 */
static void
CalcDxDy(void)
{
    Window	root, child;
    int		px, py, wx, wy;
    unsigned int mask;
    double	dx, dy, dist_sq;

    XQueryPointer(theDisplay, theWindow, &root, &child, &px, &py, &wx, &wy, &mask);
    WaylandPointer(&px, &py);
    PrevMouseX = MouseX;
    PrevMouseY = MouseY;
    PrevTarget = theTarget;
    MouseX = px + XOffset;
    MouseY = py + YOffset;
    if (NumEggs > 0) {			/* snake: the nearest egg instead */
	int i, best = 0;
	double d, bd = 1e18;

	for (i = 0; i < NumEggs; i++) {
	    d = hypot(EggX[i] - NekoX - BITMAP_WIDTH / 2, EggY[i] - NekoY - BITMAP_HEIGHT / 2);
	    if (d < bd) {
		bd = d;
		best = i;
	    }
	}
	MouseX = EggX[best];		/* head (window centre) on the egg */
	MouseY = EggY[best] + BITMAP_HEIGHT / 2;
    }
    if (ToFocus) FollowFocus();

    dx = MouseX - NekoX - BITMAP_WIDTH / 2;
    dy = MouseY - NekoY - BITMAP_HEIGHT;
    if ((ToWindow || ToFocus) && theTarget != None) {
	XWindowAttributes t;

	if (!XGetWindowAttributes(theDisplay, theTarget, &t)) {
	    if (ToWindow) {
		fprintf(stderr, "%s: Target Lost.\n", ProgramName);
		Quit();
	    }
	} else if (t.map_state == IsViewable && t.x + t.width > 0 && t.x < (int)WindowWidth
		   && t.y + t.height > 0 && t.y < (int)WindowHeight) {
	    if (ToFocus) {		/* along the window's top edge, under the pointer */
		if (MouseX < t.x + BITMAP_WIDTH / 2)
		    dx = t.x + XOffset - NekoX;
		else if (MouseX > t.x + t.width - BITMAP_WIDTH / 2)
		    dx = t.x + t.width + XOffset - NekoX - BITMAP_WIDTH;
		dy = t.y + YOffset - NekoY - BITMAP_HEIGHT;
	    } else {			/* on top of the window, in the middle */
		MouseX = t.x + t.width / 2 + XOffset;
		MouseY = t.y + YOffset;
		dx = MouseX - NekoX - BITMAP_WIDTH / 2;
		dy = MouseY - NekoY - BITMAP_HEIGHT;
	    }
	}
    }

    dist_sq = dx * dx + dy * dy;
    NekoMoveDx = NekoMoveDy = 0;
    if (dist_sq > 0) {
	double speed = NumEggs > 0 ? 2 * NekoSpeed : NekoSpeed;	/* hungry snake */
	double len = sqrt(dist_sq);

	if (len <= speed) {
	    NekoMoveDx = (int)dx;
	    NekoMoveDy = (int)dy;
	} else {
	    NekoMoveDx = (int)(speed * dx / len);
	    NekoMoveDy = (int)(speed * dy / len);
	}
    }
    if (Parked || Pressed) {		/* parked or held: don't chase */
	NekoMoveDx = NekoMoveDy = 0;
	dist_sq = 0;
    }
    if (FleeTicks > 0) {		/* straight away from the pointer */
	double ax = NekoX + BITMAP_WIDTH / 2 - px, ay = NekoY + BITMAP_HEIGHT / 2 - py;
	double len = hypot(ax, ay);

	if (NekoState != NEKO_AWAKE) FleeTicks--;	/* startled pose first */
	if (len < 1) {			/* pointer dead centre */
	    ax = 1;
	    ay = 0;
	    len = 1;
	}
	NekoMoveDx = (int)(FLEE_SPEEDUP * NekoSpeed * ax / len);
	NekoMoveDy = (int)(FLEE_SPEEDUP * NekoSpeed * ay / len);
	dist_sq = 1e9;			/* never "close enough to rest" while fleeing */
    }
    NekoDist = sqrt(dist_sq);
    UpdatePets();
    AvoidPets(dist_sq);
}

/* One tick: decide, draw, move on in the state machine, wait. */
static void
NekoThinkDraw(void)
{
    if (Dragging) {			/* being carried: the motion events draw us */
	Interval();
	return;
    }
    if (IsSnake) WaylandClicks();
    EatEggs();
    CalcDxDy();
    if (!Pressed && (NekoState <= NEKO_SLEEP || NekoState >= NEKO_U_TOGI))
	SeparatePets();			/* resting (not awake, not running) */
    /* sleep breathes slowly: change pose every 4 ticks, others every tick */
    DrawNeko(NekoX, NekoY, StatePoses[NekoState]
	     [(NekoState == NEKO_SLEEP ? NekoTickCount >> 2 : NekoTickCount) & 1]);
    TickCount();

    switch (NekoState) {
    case NEKO_STOP:			/* stood a while: scratch the edge we hit, or wash */
	if (IsNekoMoveStart()) {
	    SetNekoState(NEKO_AWAKE);
	} else if (NekoStateCount < NEKO_STOP_TIME) {
	    /* keep standing */
	} else if (NekoMoveDx < 0 && NekoX <= 0) {
	    SetNekoState(NEKO_L_TOGI);
	} else if (NekoMoveDx > 0 && NekoX >= (int)WindowWidth - BITMAP_WIDTH) {
	    SetNekoState(NEKO_R_TOGI);
	} else if ((NekoMoveDy < 0 && NekoY <= 0)
		   || (ToFocus && theTarget != None && NekoY > MouseY)) {
	    SetNekoState(NEKO_U_TOGI);
	} else if ((NekoMoveDy > 0 && NekoY >= (int)WindowHeight - BITMAP_HEIGHT)
		   || (ToFocus && theTarget != None && NekoY < MouseY - BITMAP_HEIGHT)) {
	    SetNekoState(NEKO_D_TOGI);
	} else {
	    SetNekoState(NEKO_JARE);
	}
	break;
    case NEKO_JARE:			/* wash, scratch, yawn, sleep */
	if (IsNekoMoveStart())
	    SetNekoState(NEKO_AWAKE);
	else if (NekoStateCount >= NEKO_JARE_TIME)
	    SetNekoState(NEKO_KAKI);
	break;
    case NEKO_KAKI:
	if (IsNekoMoveStart())
	    SetNekoState(NEKO_AWAKE);
	else if (NekoStateCount >= NEKO_KAKI_TIME)
	    SetNekoState(NEKO_AKUBI);
	break;
    case NEKO_AKUBI:
	if (IsNekoMoveStart())
	    SetNekoState(NEKO_AWAKE);
	else if (NekoStateCount >= NEKO_AKUBI_TIME)
	    SetNekoState(NEKO_SLEEP);
	break;
    case NEKO_SLEEP:
	if (IsNekoMoveStart()) SetNekoState(NEKO_AWAKE);
	break;
    case NEKO_AWAKE:			/* startled pose, then off we go */
	if (NekoStateCount < NEKO_AWAKE_TIME) {
	    BestDist = 1e9;		/* off to a new spot */
	    StallTicks = 0;
	    break;
	}
	/* another pet is in the way right now: keep trying for a while */
	if (PetBlocked && ++StallTicks <= STALL_TICKS) break;
	NekoDirection();
	break;
    case NEKO_U_MOVE: case NEKO_D_MOVE: case NEKO_L_MOVE: case NEKO_R_MOVE:
    case NEKO_UL_MOVE: case NEKO_UR_MOVE: case NEKO_DL_MOVE: case NEKO_DR_MOVE:
	if (IsNekoMoveStart()) {	/* new spot: start counting again */
	    BestDist = 1e9;
	    StallTicks = 0;
	}
	if (NumPets > 0) {		/* other pets keep us from it: rest here */
	    if (NekoDist < BestDist - 2) {
		BestDist = NekoDist;
		StallTicks = 0;
	    } else if (++StallTicks > STALL_TICKS) {
		BestDist = 1e9;
		StallTicks = 0;
		SetNekoState(NEKO_STOP);
		break;
	    }
	}
	if (PetBlocked) break;		/* another pet is in the way: wait */
	NekoX += NekoMoveDx;
	NekoY += NekoMoveDy;
	NekoDirection();
	if (IsWindowOver() && IsNekoDontMove()) SetNekoState(NEKO_STOP);
	break;
    case NEKO_U_TOGI: case NEKO_D_TOGI: case NEKO_L_TOGI: case NEKO_R_TOGI:
	if (IsNekoMoveStart())
	    SetNekoState(NEKO_AWAKE);
	else if (NekoStateCount >= NEKO_TOGI_TIME)
	    SetNekoState(NEKO_KAKI);
	break;
    default:
	SetNekoState(NEKO_STOP);
	break;
    }
    Interval();
}

/* ------------------------------------------------------------------------ */
/* Events and the main loop                                                  */
/* ------------------------------------------------------------------------ */

/* Handle what X sent since last tick. False: time to quit (Alt+Q on us). */
static Bool
ProcessEvent(void)
{
    XEvent	e;
    char	key[8];
    KeySym	sym;

    while (XPending(theDisplay)) {
	XNextEvent(theDisplay, &e);
	switch (e.type) {
	case Expose:
	    if (e.xexpose.count == 0) RedrawNeko();
	    break;
	/* Click = run away; press-move-release = carry it and park it there. */
	case ButtonPress:
	    if (e.xbutton.button != Button1) break;
	    Pressed = True;
	    Dragging = False;
	    PressX = e.xbutton.x_root;
	    PressY = e.xbutton.y_root;
	    GrabDX = PressX - NekoX;
	    GrabDY = PressY - NekoY;
	    break;
	case MotionNotify:
	    if (!Pressed) break;
	    if (!Dragging && abs(e.xmotion.x_root - PressX) <= DRAG_START
		&& abs(e.xmotion.y_root - PressY) <= DRAG_START) break;
	    Dragging = True;
	    NekoX = e.xmotion.x_root - GrabDX;
	    NekoY = e.xmotion.y_root - GrabDY;
	    DrawNeko(NekoX, NekoY, POSE_AWAKE);
	    break;
	case ButtonRelease:
	    if (!Pressed || e.xbutton.button != Button1) break;
	    Pressed = False;
	    if (Dragging) {		/* dropped: stay here and nap */
		Dragging = False;
		Parked = True;
		FleeTicks = 0;
		SetNekoState(NEKO_STOP);
	    } else {			/* plain click: run away, then follow again */
		Parked = False;
		FleeTicks = FLEE_TICKS;
	    }
	    break;
	case GenericEvent:		/* a click anywhere (snake game) */
	    if (e.xcookie.extension == XiOpcode && XGetEventData(theDisplay, &e.xcookie)) {
		if (e.xcookie.evtype == XI_RawButtonPress && !ShellClicks
		    && ((XIRawEvent *)e.xcookie.data)->detail == Button1)
		    LayEgg();
		XFreeEventData(theDisplay, &e.xcookie);
	    }
	    break;
	case KeyPress:
	    if (XLookupString(&e.xkey, key, sizeof(key), &sym, NULL) > 0
		&& (key[0] == 'q' || key[0] == 'Q') && (e.xkey.state & Mod1Mask))
		return False;
	    break;
	case VisibilityNotify:		/* something covered us: get back on top */
	    if (RaiseWindowDelay == 0) {
		if (BodyWin) XRaiseWindow(theDisplay, BodyWin);
		XRaiseWindow(theDisplay, theWindow);
		RaiseWindowDelay = RAISE_WAIT;
	    }
	    break;
	}
    }
    return True;
}

/* Start next to the pointer, set the tick timer, and run. */
static void
ProcessNeko(void)
{
    struct itimerval tick;

    /* our own spot by the pointer, not the middle of the screen on top of
     * every other pet */
    NekoX = (WindowWidth - BITMAP_WIDTH / 2) / 2;
    NekoY = (WindowHeight - BITMAP_HEIGHT / 2) / 2;
    if (!ToWindow && !ToFocus) {
	Window		r, c;
	int		px, py, wx, wy;
	unsigned int	mask;

	if (XQueryPointer(theDisplay, theRoot, &r, &c, &px, &py, &wx, &wy, &mask)) {
	    WaylandPointer(&px, &py);
	    NekoX = px + XOffset - BITMAP_WIDTH / 2;
	    NekoY = py + YOffset - BITMAP_HEIGHT;
	    IsWindowOver();
	}
    }
    NekoLastX = NekoX;
    NekoLastY = NekoY;
    SetNekoState(NEKO_STOP);

    tick.it_interval.tv_sec = tick.it_value.tv_sec = IntervalTime / 1000000;
    tick.it_interval.tv_usec = tick.it_value.tv_usec = IntervalTime % 1000000;
    setitimer(ITIMER_REAL, &tick, NULL);
    do {
	NekoThinkDraw();
    } while (!QuitRequested && ProcessEvent());
}

/* The tick timer: only wakes pause() in Interval(). */
static void
OnAlarm(int sig)
{
    (void)sig;
}

/* SIGINT/TERM/QUIT: only set a flag; calling Xlib from here can deadlock. */
static void
RequestQuit(int sig)
{
    (void)sig;
    QuitRequested = 1;
}

/* A pet or target window went away while we looked at it: fine. Else exit. */
static int
NekoErrorHandler(Display *dpy, XErrorEvent *err)
{
    char msg[80];

    if (err->error_code == BadWindow || err->error_code == BadDrawable) return 0;
    XGetErrorText(dpy, err->error_code, msg, sizeof(msg));
    fprintf(stderr, "%s: X error, exiting.\n%s\n", ProgramName, msg);
    exit(1);
}

static void
Usage(void)
{
    int i;

    fprintf(stderr, "Usage: %s [<options>]\n\nOptions are:\n"
	"-display <display>     : appear on this display\n"
	"-fg <color>            : foreground colour\n"
	"-bg <color>            : background colour\n"
	"-speed <dots>          : px per step\n"
	"-time <microseconds>   : time per step\n"
	"-idle <dots>           : pointer moves under this don't wake it\n"
	"-name <name>           : name of the pet's window\n"
	"-towindow              : chase a window (click it)\n"
	"-toname <name>         : chase the window called name\n"
	"-tofocus               : run along the top of the focused window\n"
	"-rv                    : reverse video\n"
	"-noshape               : square window\n"
	"-position <geometry>   : where to sit relative to the pointer, e.g. +40+12\n"
	"-debug                 : synchronous X (slow)\n"
	"-cursor <number>       : font cursor to leave on the screen when quitting\n",
	ProgramName);
    for (i = 0; i < NUM_ANIMALS; i++)
	fprintf(stderr, "-%-21s : be a %s\n", Animals[i].name, Animals[i].name);
}

/* The value after option argv[*i]. */
static char *
NextArg(int argc, char **argv, int *i)
{
    if (++*i >= argc) {
	fprintf(stderr, "%s: %s needs a value.\n", ProgramName, argv[*i - 1]);
	exit(1);
    }
    return argv[*i];
}

static void
GetArguments(int argc, char **argv)
{
    int i, a;

    for (i = 1; i < argc; i++) {
	char *o = argv[i];

	if (strncmp(o, "-h", 2) == 0) {
	    Usage();
	    exit(0);
	} else if (strcmp(o, "-display") == 0) {
	    DisplayName = NextArg(argc, argv, &i);
	} else if (strcmp(o, "-speed") == 0) {
	    NekoSpeed = atof(NextArg(argc, argv, &i));
	} else if (strcmp(o, "-time") == 0) {
	    IntervalTime = atol(NextArg(argc, argv, &i));
	} else if (strcmp(o, "-idle") == 0) {
	    IdleSpace = atoi(NextArg(argc, argv, &i));
	} else if (strcmp(o, "-name") == 0) {
	    WindowName = NextArg(argc, argv, &i);
	} else if (strcmp(o, "-towindow") == 0) {
	    ToWindow = True;
	    ToFocus = False;
	} else if (strcmp(o, "-toname") == 0) {
	    TargetName = NextArg(argc, argv, &i);
	    ToWindow = True;
	    ToFocus = False;
	} else if (strcmp(o, "-tofocus") == 0) {
	    ToFocus = True;
	    ToWindow = False;
	} else if (strcmp(o, "-fg") == 0 || strcmp(o, "-foreground") == 0) {
	    Foreground = NextArg(argc, argv, &i);
	} else if (strcmp(o, "-bg") == 0 || strcmp(o, "-background") == 0) {
	    Background = NextArg(argc, argv, &i);
	} else if (strcmp(o, "-rv") == 0) {
	    ReverseVideo = True;
	} else if (strcmp(o, "-noshape") == 0) {
	    NoShape = True;
	} else if (strcmp(o, "-position") == 0) {
	    unsigned int w, h;		/* a geometry's size: not used */

	    XParseGeometry(NextArg(argc, argv, &i), &XOffset, &YOffset, &w, &h);
	} else if (strcmp(o, "-debug") == 0) {
	    Synchronous = True;
	} else if (strcmp(o, "-cursor") == 0) {
	    RestoredCursor = atoi(NextArg(argc, argv, &i));
	} else {			/* -<animal> */
	    for (a = 0; a < NUM_ANIMALS && strcmp(o + 1, Animals[a].name) != 0; a++)
		;
	    if (o[0] != '-' || a == NUM_ANIMALS) {
		fprintf(stderr, "%s: Unknown option \"%s\".\n", ProgramName, o);
		Usage();
		exit(1);
	    }
	    NekoMoyou = a;
	}
    }
}

int
main(int argc, char **argv)
{
    ProgramName = argv[0];
    GetArguments(argc, argv);
    XSetErrorHandler(NekoErrorHandler);
    InitScreen();
    signal(SIGALRM, OnAlarm);
    signal(SIGINT, RequestQuit);
    signal(SIGTERM, RequestQuit);
    signal(SIGQUIT, RequestQuit);
    SinPiPer8Times3 = sin(M_PI * 3 / 8);
    SinPiPer8 = sin(M_PI / 8);
    ProcessNeko();
    Quit();
    return 0;
}
