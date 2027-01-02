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
#include <X11/Xlib.h>
#include "animation.h"
#include "input.h"

#define WIN 700			/* dimensions de bibx.c */
#define SIZE 600
#define MARGIN 50
#define MINR 20			/* rayon minimal du cercle de capture, en pixels */
#define FRAME 0.02		/* duree minimale d'une image, en secondes */

extern Display *_display;	/* bibx.c */
extern Window _window;
extern GC _gc;
int setcolor (int c);

static double ox, oy, scale;

static int gx (double x) { return MARGIN+(int)floor (scale*(x-ox)+0.5); }
static int gy (double y) { return MARGIN+SIZE-(int)floor (scale*(y-oy)+0.5); }

double clock_now (void)
{
struct timespec ts;
	clock_gettime (CLOCK_MONOTONIC, &ts);
	return ts.tv_sec+1e-9*ts.tv_nsec;
}

static void seg (Drawable d, double xa, double ya, double xb, double yb)
{
	/* hors de la fenetre ; de plus X11 n'accepte que des coordonnees sur 16 bits */
	if (fmax (gx(xa), gx(xb)) < 0 || fmin (gx(xa), gx(xb)) > WIN ||
	    fmax (gy(ya), gy(yb)) < 0 || fmin (gy(ya), gy(yb)) > WIN) return;
	XDrawLine (_display, d, _gc, gx(xa), gy(ya), gx(xb), gy(yb));
}

void draw_disc (Drawable d, int x, int y, int r, int fill)
{
	if (fill) XFillArc (_display, d, _gc, x-r, y-r, 2*r, 2*r, 0, 360*64);
	else XDrawArc (_display, d, _gc, x-r, y-r, 2*r, 2*r, 0, 360*64);
}

double car_size (double r)
{
	return r <= 0 ? 13 : fmax (5, fmin (13, 0.75*r));
}

void draw_car (Drawable d, int x, int y, double cap, double size)
{
static double r[3] = { 1, 0.77, 0.77 }, b[3] = { 0, 2.5, -2.5 };
XPoint p[3];
int i;
	for (i=0; i<3; i++)
	{
		p[i].x = x+(int)floor (size*r[i]*cos(cap+b[i])+0.5);
		p[i].y = y-(int)floor (size*r[i]*sin(cap+b[i])+0.5);
	}
	XFillPolygon (_display, d, _gc, p, 3, Convex, CoordModeOrigin);
}

/* Trajectoires : completes en gris, et en couleur jusqu'au point k */
static void draw_paths (Path *p, Pixmap d, int k)
{
int i;
	setcolor (8);
	for (i=k+1; i<p->n; i++)
	{
		seg (d, p->x1[i-1], p->y1[i-1], p->x1[i], p->y1[i]);
		seg (d, p->x2[i-1], p->y2[i-1], p->x2[i], p->y2[i]);
	}
	setcolor (12);
	for (i=1; i<=k; i++) seg (d, p->x1[i-1], p->y1[i-1], p->x1[i], p->y1[i]);
	setcolor (10);
	for (i=1; i<=k; i++) seg (d, p->x2[i-1], p->y2[i-1], p->x2[i], p->y2[i]);
}

/* Centre la vue sur les deux joueurs, a l'echelle qui rend le cercle de capture
   bien visible, ou moins s'ils sont eloignes */
static void follow (double x1, double y1, double x2, double y2, double l)
{
	scale = fmin (fmin (MINR/l, 300), SIZE/(1.3*hypot (x2-x1, y2-y1)+1e-9));
	ox = (x1+x2-SIZE/scale)/2;
	oy = (y1+y2-SIZE/scale)/2;
}

/* Un point a chaque position entiere (tous les pas), pour voir le mouvement */
static void draw_dots (Pixmap d)
{
int i, j, pas = (int)ceil (20/scale);
double x0 = ox-MARGIN/scale, y0 = oy-MARGIN/scale, w = WIN/scale;
	setcolor (8);
	for (i=(int)ceil (x0/pas); i*pas<=x0+w; i++)
	for (j=(int)ceil (y0/pas); j*pas<=y0+w; j++)
		XDrawPoint (_display, d, _gc, gx(i*pas), gy(j*pas));
}

static void play (Path *p, double tend, double speed, double l, Pixmap image)
{
int k = 0;			/* dernier point atteint */
int moving = l > 0 && scale*l < MINR;
double start, begin, t, h, x1, y1, cap, x2, y2;
char s[50];
	start = clock_now ();
	while (1)
	{
		begin = clock_now ();
		t = fmin ((begin-start)*speed, tend);
		while (k+1<p->n && p->t[k+1]<=t) k++;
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
		setcolor (0);
		XFillRectangle (_display, image, _gc, 0, 0, WIN, WIN);
		if (moving)
		{
			follow (x1, y1, x2, y2, l);
			draw_dots (image);
		}
		draw_paths (p, image, k);
		setcolor (12);
		seg (image, p->x1[k], p->y1[k], x1, y1);
		draw_car (image, gx(x1), gy(y1), cap, car_size (scale*l));
		if (l > 0) draw_disc (image, gx(x1), gy(y1), (int)(scale*l), 0);
		setcolor (10);
		seg (image, p->x2[k], p->y2[k], x2, y2);
		draw_disc (image, gx(x2), gy(y2), 4, 1);
		setcolor (15);
		sprintf (s, "t = %.2f", t);
		XDrawString (_display, image, _gc, 20, 25, s, strlen (s));
		XCopyArea (_display, image, _window, _gc, 0, 0, WIN, WIN, 0, 0);
		XSync (_display, False);
		if (t >= tend || input_ready ()) break;
		h = FRAME-(clock_now ()-begin);
		if (h > 0) usleep ((useconds_t)(1e6*h));
	}
}

void animation (Path *p, double tend, double speed,
		double vx, double vy, double size, double l)
{
Pixmap image;
XWindowAttributes wa;
char c;
int x, y;
	if (p->n < 1 || speed <= 0) return;
	XGetWindowAttributes (_display, _window, &wa);
	image = XCreatePixmap (_display, _window, WIN, WIN, wa.depth);
	XSetGraphicsExposures (_display, _gc, False);
	do
	{
		printf ("Animation (Entree ou clic : interrompre)\n");
		fflush (stdout);
		flush_clicks ();
		ox = vx;
		oy = vy;
		scale = SIZE/size;
		play (p, tend, speed, l, image);
		/* ligne qui a servi a interrompre */
		if (keyboard_ready ()) wait_input (&c, &x, &y);
		c = pause_input ("Entree ou clic : suite, r puis Entree : revoir l'animation");
	}
	while (c == 'r' || c == 'R');
	XFreePixmap (_display, image);
}
