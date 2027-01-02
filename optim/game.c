/*
 * Partie contre l'ordinateur, pour chauffeur.c et chauffeur_isaacs.c.
 *
 * Le joueur dirige la voiture ou le pieton avec la souris : son joueur va vers
 * le pointeur. L'ordinateur joue la strategie optimale en boucle fermee : il la
 * recalcule a chaque instant d'apres la position reelle.
 */

#include <stdio.h>
#include <string.h>
#include <math.h>
#include <unistd.h>
#include <X11/Xlib.h>
#include "animation.h"
#include "input.h"
#include "game.h"

#define WIN 700			/* dimensions de bibx.c */
#define PI 3.14159265358979323846
#define STEP 0.02		/* duree maximale d'un pas */
#define FRAME 0.02		/* duree minimale d'une image, en secondes */
#define MAXTRACE 20000

extern Display *_display;	/* bibx.c */
extern Window _window;
extern GC _gc;
int setcolor (int c);

int game_move (Game *g, Position *p, double u, double psi, double v, double h)
{
double d = g->k*u*h/2, c;
	/* corde de l'arc de cercle */
	c = g->v1*h*(fabs (d) > 1e-9 ? sin (d)/d : 1);
	p->x1 += c*cos(p->a+d);
	p->y1 += c*sin(p->a+d);
	p->a += 2*d;
	p->x2 += v*h*cos(psi);
	p->y2 += v*h*sin(psi);
	p->t += h;
	return hypot (p->x2-p->x1, p->y2-p->y1) <= g->l;
}

/* Position relative du pieton dans le repere de la voiture */
static void relative (Position *p, double *x, double *y)
{
double dx = p->x2-p->x1, dy = p->y2-p->y1;
	*x = dx*cos(p->a)+dy*sin(p->a);
	*y = -dx*sin(p->a)+dy*cos(p->a);
}

double steer (Game *g, Position *p, double x, double y, double h)
{
double d = remainder (atan2 (y-p->y1, x-p->x1)-p->a, 2*PI)/(g->k*h);
	return d > 1 ? 1 : d < -1 ? -1 : d;
}

/* ------------------------------------------------------------------ */
/* Affichage                                                           */

static double cx, cy, scale;		/* centre de la vue, pixels par unite */
static double tx1[MAXTRACE], ty1[MAXTRACE], tx2[MAXTRACE], ty2[MAXTRACE];
static int nt;

static int gx (double x) { return WIN/2+(int)floor (scale*(x-cx)+0.5); }
static int gy (double y) { return WIN/2-(int)floor (scale*(y-cy)+0.5); }

/* La vue suit les deux joueurs, en douceur : r = 1 pour un placement immediat */
static void camera (Position *p, double r)
{
double s = WIN/fmax (8, 1.6*hypot (p->x2-p->x1, p->y2-p->y1));
	cx += r*((p->x1+p->x2)/2-cx);
	cy += r*((p->y1+p->y2)/2-cy);
	scale += r*(s-scale);
}

static void trace (Drawable d, double *x, double *y, int color)
{
static XPoint q[MAXTRACE];
int i;
	for (i=0; i<nt; i++)
	{
		q[i].x = gx(x[i]);
		q[i].y = gy(y[i]);
	}
	setcolor (color);
	XDrawLines (_display, d, _gc, q, nt, CoordModeOrigin);
}

static void text (Drawable d, int y, int color, char *s)
{
	setcolor (color);
	XDrawString (_display, d, _gc, 20, y, s, strlen (s));
}

static void draw (Game *g, Position *p, Pixmap image, int mx, int my, char *message)
{
int i, j;
double x, y, v;
char s[100];
	setcolor (0);
	XFillRectangle (_display, image, _gc, 0, 0, WIN, WIN);
	/* quadrillage de points, qui fait voir le mouvement */
	setcolor (8);
	for (i=(int)ceil (cx-WIN/2/scale); i<=cx+WIN/2/scale; i++)
	for (j=(int)ceil (cy-WIN/2/scale); j<=cy+WIN/2/scale; j++)
		XDrawPoint (_display, image, _gc, gx(i), gy(j));
	trace (image, tx1, ty1, 12);
	trace (image, tx2, ty2, 10);
	setcolor (12);
	draw_car (image, gx(p->x1), gy(p->y1), p->a, car_size (scale*g->l));
	draw_disc (image, gx(p->x1), gy(p->y1), (int)(scale*g->l), 0);
	setcolor (10);
	draw_disc (image, gx(p->x2), gy(p->y2), 4, 1);
	/* le pointeur, de la couleur du joueur */
	setcolor (g->human_car ? 12 : 10);
	XDrawLine (_display, image, _gc, mx-6, my, mx+6, my);
	XDrawLine (_display, image, _gc, mx, my-6, mx, my+6);

	relative (p, &x, &y);
	v = g->value (x, y);
	if (hypot (x, y) <= g->l) sprintf (s, "t = %.2f   capture", p->t);
	else if (v >= g->vmax) sprintf (s, "t = %.2f   le pieton peut s'echapper", p->t);
	else sprintf (s, "t = %.2f   capture prevue a t = %.2f", p->t, p->t+v);
	text (image, 25, 15, s);
	text (image, 45, g->human_car ? 12 : 10, message);
	XCopyArea (_display, image, _window, _gc, 0, 0, WIN, WIN, 0, 0);
	XSync (_display, False);
}

static void pointer (int *mx, int *my)
{
Window r, c;
int rx, ry;
unsigned int mask;
	XQueryPointer (_display, _window, &r, &c, &rx, &ry, mx, my, &mask);
}

/* Lit la ligne qui a servi a commencer ou a arreter, s'il y en a une */
static void discard_line ()
{
char c;
int x, y;
	if (keyboard_ready ()) wait_input (&c, &x, &y);
}

/* ------------------------------------------------------------------ */

/* Une partie ; renvoie 1 s'il y a eu capture, 0 si le joueur a arrete */
static int play (Game *g, Position *p, Pixmap image)
{
int mx, my, i, n, end = 0;
double last, begin, start, h, x, y, u, psi, v, px, py;
	nt = 0;
	camera (p, 1);
	flush_clicks ();
	do
	{
		pointer (&mx, &my);
		draw (g, p, image, mx, my, g->human_car ?
			"Vous conduisez la voiture : elle va vers le pointeur. Cliquez pour commencer" :
			"Vous etes le pieton : il va vers le pointeur. Cliquez pour commencer");
	}
	while (!wait_delay (FRAME));
	last = start = clock_now ();
	while (!end)
	{
		begin = clock_now ();
		/* si l'affichage est trop lent, le jeu ralentit */
		h = fmin (begin-last, 0.1)*g->speed;
		last = begin;
		pointer (&mx, &my);
		px = cx+(mx-WIN/2)/scale;
		py = cy-(my-WIN/2)/scale;
		n = (int)ceil (h/STEP);
		for (i=0; i<n && !end; i++)
		{
			relative (p, &x, &y);
			v = g->v2;
			if (g->human_car)
			{
				u = steer (g, p, px, py, h/n);
				psi = p->a+g->ped (x, y, u);
			}
			else
			{
				u = g->car (x, y);
				psi = atan2 (py-p->y2, px-p->x2);
				/* arrive au pointeur, il s'arrete */
				v = fmin (v, hypot (px-p->x2, py-p->y2)/(h/n));
			}
			end = game_move (g, p, u, psi, v, h/n);
		}
		if (nt < MAXTRACE)
		{
			tx1[nt] = p->x1;
			ty1[nt] = p->y1;
			tx2[nt] = p->x2;
			ty2[nt++] = p->y2;
		}
		camera (p, 0.05);
		draw (g, p, image, mx, my, end ? "Partie terminee" : "Clic ou Entree : arreter");
		/* un double clic au depart ne doit pas arreter la partie */
		if (begin-start < 0.5) flush_clicks ();
		else if (!end && input_ready ())
		{
			discard_line ();
			return 0;
		}
		h = FRAME-(clock_now ()-begin);
		if (h > 0) usleep ((useconds_t)(1e6*h));
	}
	return 1;
}

void play_game (Game *g, Position start)
{
Pixmap image;
XWindowAttributes wa;
Position p;
double x, y, v;
char c;
	XGetWindowAttributes (_display, _window, &wa);
	image = XCreatePixmap (_display, _window, WIN, WIN, wa.depth);
	XSetGraphicsExposures (_display, _gc, False);
	relative (&start, &x, &y);
	v = g->value (x, y);
	do
	{
		p = start;
		p.t = 0;
		printf ("Cliquez dans la fenetre pour commencer la partie\n");
		fflush (stdout);
		if (play (g, &p, image))
		{
			printf ("Capture a t = %.2f. ", p.t);
			if (v >= g->vmax) printf ("Le pieton aurait pu s'echapper.\n");
			else printf ("Si les deux jouaient parfaitement : environ %.2f.\n", v);
		}
		else printf ("Partie arretee a t = %.2f\n", p.t);
		c = pause_input ("Entree ou clic : suite, r puis Entree : rejouer");
	}
	while (c == 'r' || c == 'R');
	XFreePixmap (_display, image);
}
