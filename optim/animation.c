/*
 * Animation du deplacement de la voiture et du pieton,
 * commune a chauffeur.c et chauffeur_isaacs.c.
 *
 * Chaque image est preparee hors de l'ecran puis copiee d'un coup dans la
 * fenetre, pour eviter le scintillement. La position affichee est calculee
 * d'apres l'horloge : la vitesse ne depend pas de celle de l'affichage.
 */

#include <stdio.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <unistd.h>
#include <sys/select.h>
#include <X11/Xlib.h>
#include "animation.h"

#define WIN 700			/* dimensions de bibx.c */
#define SIZE 600
#define MARGIN 50
#define FRAME 0.02		/* duree minimale d'une image, en secondes */

extern Display *_display;	/* bibx.c */
extern Window _window;
extern GC _gc;
int setcolor (int c);

static double ox, oy, scale;

static int gx (double x) { return MARGIN+(int)floor (scale*(x-ox)+0.5); }
static int gy (double y) { return MARGIN+SIZE-(int)floor (scale*(y-oy)+0.5); }

static double now ()
{
struct timespec ts;
	clock_gettime (CLOCK_MONOTONIC, &ts);
	return ts.tv_sec+1e-9*ts.tv_nsec;
}

/* Une ligne (ou la fin de l'entree) est-elle disponible au clavier ? */
static int key_pressed ()
{
fd_set f;
struct timeval tv = { 0, 0 };
	FD_ZERO (&f);
	FD_SET (0, &f);
	return select (1, &f, NULL, NULL, &tv) > 0;
}

static void seg (Drawable d, double xa, double ya, double xb, double yb)
{
	XDrawLine (_display, d, _gc, gx(xa), gy(ya), gx(xb), gy(yb));
}

static void disc (Drawable d, int x, int y, int r, int fill)
{
	if (fill) XFillArc (_display, d, _gc, x-r, y-r, 2*r, 2*r, 0, 360*64);
	else XDrawArc (_display, d, _gc, x-r, y-r, 2*r, 2*r, 0, 360*64);
}

/* Triangle pointant dans la direction cap */
static void car (Drawable d, double x, double y, double cap)
{
static double r[3] = { 13, 10, 10 }, b[3] = { 0, 2.5, -2.5 };
XPoint p[3];
int i;
	for (i=0; i<3; i++)
	{
		p[i].x = gx(x)+(int)floor (r[i]*cos(cap+b[i])+0.5);
		p[i].y = gy(y)-(int)floor (r[i]*sin(cap+b[i])+0.5);
	}
	XFillPolygon (_display, d, _gc, p, 3, Convex, CoordModeOrigin);
}

static void play (Path *p, double tend, double speed, double l, Pixmap fond, Pixmap image)
{
int i, j, k = 0;			/* le trace est fait jusqu'au point k */
double start, begin, t, h, x1, y1, cap, x2, y2;
char s[50];
	/* fond : trajectoires completes en gris */
	setcolor (0);
	XFillRectangle (_display, fond, _gc, 0, 0, WIN, WIN);
	setcolor (8);
	for (i=1; i<p->n; i++)
	{
		seg (fond, p->x1[i-1], p->y1[i-1], p->x1[i], p->y1[i]);
		seg (fond, p->x2[i-1], p->y2[i-1], p->x2[i], p->y2[i]);
	}
	start = now ();
	while (1)
	{
		begin = now ();
		t = fmin ((begin-start)*speed, tend);
		/* le chemin deja parcouru s'ajoute au fond, en couleur */
		for (i=k; i+1<p->n && p->t[i+1]<=t; i++);
		setcolor (12);
		for (j=k; j<i; j++) seg (fond, p->x1[j], p->y1[j], p->x1[j+1], p->y1[j+1]);
		setcolor (10);
		for (j=k; j<i; j++) seg (fond, p->x2[j], p->y2[j], p->x2[j+1], p->y2[j+1]);
		k = i;
		x1 = p->x1[k];
		y1 = p->y1[k];
		cap = p->cap[k];
		x2 = p->x2[k];
		y2 = p->y2[k];
		if (k+1 < p->n)
		{
			h = (t-p->t[k])/(p->t[k+1]-p->t[k]);
			x1 += h*(p->x1[k+1]-x1);
			y1 += h*(p->y1[k+1]-y1);
			cap += h*(p->cap[k+1]-cap);
			x2 += h*(p->x2[k+1]-x2);
			y2 += h*(p->y2[k+1]-y2);
		}
		XCopyArea (_display, fond, image, _gc, 0, 0, WIN, WIN, 0, 0);
		setcolor (12);
		seg (image, p->x1[k], p->y1[k], x1, y1);
		car (image, x1, y1, cap);
		if (l > 0) disc (image, gx(x1), gy(y1), (int)(scale*l), 0);
		setcolor (10);
		seg (image, p->x2[k], p->y2[k], x2, y2);
		disc (image, gx(x2), gy(y2), 4, 1);
		setcolor (15);
		sprintf (s, "t = %.2f", t);
		XDrawString (_display, image, _gc, 20, 25, s, strlen (s));
		XCopyArea (_display, image, _window, _gc, 0, 0, WIN, WIN, 0, 0);
		XSync (_display, False);
		if (t >= tend || key_pressed ()) break;
		h = FRAME-(now ()-begin);
		if (h > 0) usleep ((useconds_t)(1e6*h));
	}
}

void animation (Path *p, double tend, double speed,
		double vx, double vy, double size, double l)
{
Pixmap fond, image;
XWindowAttributes wa;
char buf[100];
	if (p->n < 1 || speed <= 0) return;
	ox = vx;
	oy = vy;
	scale = SIZE/size;
	XGetWindowAttributes (_display, _window, &wa);
	fond = XCreatePixmap (_display, _window, WIN, WIN, wa.depth);
	image = XCreatePixmap (_display, _window, WIN, WIN, wa.depth);
	XSetGraphicsExposures (_display, _gc, False);
	do
	{
		printf ("Animation (Entree : interrompre)\n");
		fflush (stdout);
		play (p, tend, speed, l, fond, image);
		/* ligne qui a servi a interrompre */
		if (key_pressed () && fgets (buf, sizeof(buf), stdin) == NULL) break;
		printf ("Entree : fin, r puis Entree : revoir l'animation\n");
		fflush (stdout);
		if (fgets (buf, sizeof(buf), stdin) == NULL) break;
	}
	while (buf[0] == 'r' || buf[0] == 'R');
	XFreePixmap (_display, fond);
	XFreePixmap (_display, image);
}
