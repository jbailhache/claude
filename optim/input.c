/*
 * Clavier et souris, pour chauffeur.c et chauffeur_isaacs.c.
 *
 * Le clavier est celui du terminal (entree standard), la souris celle de la
 * fenetre graphique. On lit l'entree standard sans le tampon de stdio, sinon
 * select() ne verrait pas les lignes deja lues d'avance.
 */

#include <stdio.h>
#include <math.h>
#include <unistd.h>
#include <sys/select.h>
#include <X11/Xlib.h>
#include "input.h"

#define SIZE 600		/* comme dans les deux programmes */
#define MARGIN 50

extern Display *_display;	/* bibx.c */
extern Window _window;
int setcolor (int c);
void circle (int x, int y, int radius);

/* Clic du bouton gauche deja recu ? (les autres evenements sont ignores) */
static int get_click (int *px, int *py)
{
static int selected = 0;
XEvent e;
	if (!selected)
	{
		XSelectInput (_display, _window, ButtonPressMask);
		selected = 1;
	}
	while (XPending (_display) > 0)
	{
		XNextEvent (_display, &e);
		if (e.type == ButtonPress && e.xbutton.button == Button1)
		{
			*px = e.xbutton.x;
			*py = e.xbutton.y;
			return 1;
		}
	}
	return 0;
}

void flush_clicks (void)
{
int x, y;
	XSync (_display, False);
	while (get_click (&x, &y));
}

/* Attend (wait = 1) ou teste (wait = 0) l'arrivee de donnees au clavier */
static int keyboard (int wait)
{
fd_set f;
struct timeval tv = { 0, 0 };
int fd = ConnectionNumber (_display);
	FD_ZERO (&f);
	FD_SET (0, &f);
	if (wait) FD_SET (fd, &f);
	if (select (wait ? fd+1 : 1, &f, NULL, NULL, wait ? NULL : &tv) <= 0) return 0;
	return FD_ISSET (0, &f);
}

int wait_input (char *pc, int *px, int *py)
{
char c;
int n = 0;
	*pc = 0;
	while (1)
	{
		if (get_click (px, py)) return INPUT_CLICK;
		if (keyboard (1)) break;
	}
	while (read (0, &c, 1) == 1)
	{
		if (c == '\n') return INPUT_LINE;
		if (n++ == 0) *pc = c;
	}
	return n > 0 ? INPUT_LINE : INPUT_EOF;
}

int keyboard_ready (void)
{
	return keyboard (0);
}

int input_ready (void)
{
int x, y;
	return get_click (&x, &y) || keyboard (0);
}

int wait_delay (double delay)
{
int x, y, i, n = (int)ceil (delay/0.02);
char c;
	for (i=0; i<n; i++)
	{
		if (get_click (&x, &y)) return 1;
		if (keyboard (0))
		{
			wait_input (&c, &x, &y);
			return 1;
		}
		usleep (20000);
	}
	return 0;
}

char pause_input (char *s)
{
char c;
int x, y;
	printf ("%s\n", s);
	fflush (stdout);
	flush_clicks ();
	wait_input (&c, &x, &y);
	return c;
}

static void mark (int px, int py)
{
	setcolor (0);
	circle (px, py, 6);
	setcolor (15);
	circle (px, py, 5);
	circle (px, py, 1);
}

int choose_position (int first, double vx, double vy, double size, double lim,
		     double *x, double *y)
{
int r, px, py;
char c;
double xn, yn;
	mark (MARGIN+(int)(SIZE*(*x-vx)/size), MARGIN+SIZE-(int)(SIZE*(*y-vy)/size));
	printf ("Cliquez sur la carte pour choisir la position du pieton. Entree : %s\n",
		first ? "garder celle qui est marquee" : "fin");
	fflush (stdout);
	flush_clicks ();
	while (1)
	{
		r = wait_input (&c, &px, &py);
		if (r != INPUT_CLICK) return first;
		xn = vx+(px-MARGIN)*size/SIZE;
		yn = vy+(MARGIN+SIZE-py)*size/SIZE;
		if (fabs (xn) <= lim && fabs (yn) <= lim) break;
		printf ("Ce point est hors de la carte\n");
		fflush (stdout);
	}
	*x = xn;
	*y = yn;
	mark (px, py);
	return 2;
}
