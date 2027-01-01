/*
 * Jeu du chauffeur homicide de Rufus Isaacs : resolution par les adjoints,
 * en remontant le temps depuis la capture.
 *
 * build : cc -o chauffeur chauffeur.c graphics.c -lX11 -lm
 *
 * Les versions precedentes (chauffeur_orig.c, chauffeur_new*.c) cherchaient
 * les valeurs des adjoints a l'instant initial, ou rien ne les impose. Ici on
 * part de la capture, ou elles sont connues, et on integre a rebours.
 *
 * Etat : position (x,y) du pieton dans le repere de la voiture, x vers
 * l'avant, y vers la gauche ; u = virage (-1 a 1, > 0 a gauche), psi =
 * direction du pieton ; vitesses v1 = 1 et v2, rayon de braquage 1, capture
 * a la distance l. (Notations de optim.pdf : x1 = -y, x2 = x, u1 = -u.)
 *
 *	dx/dt = -v1 + u y + v2 cos psi		dy/dt = -u x + v2 sin psi
 *
 * Le jeu est a somme nulle (cout = temps de capture) : un seul couple
 * d'adjoints (p,q) = grad V suffit, celui du pieton est l'oppose.
 *
 *	H = 1 + p dx/dt + q dy/dt,	min_u max_psi H = 0
 *	u = signe (q x - p y),		psi = direction de (p,q)
 *	dp/dt = -dH/dx = u q,		dq/dt = -dH/dy = -u p
 *
 * A la capture, au point (l cos phi, l sin phi), (p,q) est normal au cercle
 * et H = 0 donne sa norme 1/(v1 cos phi - v2) : il faut cos phi > v2/v1.
 *
 * En remontant le temps on obtient, a une symetrie gauche-droite pres :
 *  - phi > 0 : la voiture braque a fond jusqu'a la capture ;
 *  - phi = 0 : poursuite en ligne droite (ligne universelle), de duree s,
 *    precedee d'un virage a fond de duree t ;
 *  - cos phi = v2/v1 : la barriere. Le pieton situe au dela ne peut pas etre
 *    pris directement : la voiture doit d'abord s'eloigner. Cette manoeuvre
 *    n'est pas calculee ici, voir chauffeur_isaacs.c.
 *
 * Il reste 2 inconnues (s ou phi, et t), determinees par la position initiale
 * (x0,y0) avec la methode de Newton : on affiche les trajectoires successives.
 */

#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <unistd.h>
#include "graphics.h"

void cleardevice (void);
int setcolor (int c);
void line (int x1, int y1, int x2, int y2);
void circle (int x, int y, int radius);

#define pi 3.14159265358979323846
#define dt 0.01
#define MAXPTS 20000

#define SIZE 600
#define MARGIN 50

double v1 = 1, v2 = 0.3, l = 0.5;
double phib;			/* angle du bord de la partie utile */

typedef struct { double x, y, p, q; } State;

/* Trajectoire calculee, rangee de la capture (0) vers le debut (n-1) */
typedef struct
{
	int n;
	State e[MAXPTS];
	double t[MAXPTS];	/* temps restant avant la capture */
	double u[MAXPTS];	/* virage entre les points i et i-1 */
} Traj;

/* ------------------------------------------------------------------ */
/* Equations                                                           */

/* Derivees par rapport au temps, le pieton suivant (p,q) */
State deriv (State e, double u)
{
State d;
double r = sqrt (e.p*e.p+e.q*e.q);
	d.x = -v1 + u*e.y + v2*e.p/r;
	d.y = -u*e.x + v2*e.q/r;
	d.p = u*e.q;
	d.q = -u*e.p;
	return d;
}

State add (State e, double h, State d)
{
	e.x += h*d.x;
	e.y += h*d.y;
	e.p += h*d.p;
	e.q += h*d.q;
	return e;
}

/* Un pas de Runge-Kutta ; h < 0 pour remonter le temps */
State rk4 (State e, double u, double h)
{
State a, b, c, d;
	a = deriv (e, u);
	b = deriv (add (e, h/2, a), u);
	c = deriv (add (e, h/2, b), u);
	d = deriv (add (e, h, c), u);
	e = add (e, h/6, a);
	e = add (e, h/3, b);
	e = add (e, h/3, c);
	return add (e, h/6, d);
}

/* H = 0 tout au long d'une trajectoire optimale */
double hamiltonian (State e, double u)
{
State d = deriv (e, u);
	return 1 + e.p*d.x + e.q*d.y;
}

/* Remonte le temps pendant la duree T avec la commande u */
void backward (Traj *tr, double u, double T)
{
int i, n = (int)ceil (T/dt-1e-9);
	for (i=0; i<n && tr->n<MAXPTS; i++)
	{
		tr->e[tr->n] = rk4 (tr->e[tr->n-1], u, -T/n);
		tr->t[tr->n] = tr->t[tr->n-1] + T/n;
		tr->u[tr->n] = u;
		tr->n++;
	}
}

/* Trajectoire se terminant par un virage de sens side (+1 gauche, -1 droite).
   s >= 0 : ligne droite finale de duree s ; s < 0 : capture en virage,
   sous l'angle phi = -s. t = duree du virage. */
void traj (Traj *tr, int side, double s, double t)
{
double phi = s < 0 ? -s : 0, r;
	r = 1/(v1*cos(phi)-v2);
	tr->n = 1;
	tr->e[0].x = l*cos(phi);
	tr->e[0].y = side*l*sin(phi);
	tr->e[0].p = r*cos(phi);
	tr->e[0].q = side*r*sin(phi);
	tr->t[0] = 0;
	tr->u[0] = 0;
	if (s > 0) backward (tr, 0, s);
	backward (tr, side, t);
}

/* ------------------------------------------------------------------ */
/* Barriere (cote gauche)                                              */

Traj barrier;
double xcross = -1;	/* > 0 : les deux barrieres se coupent en (xcross,0),
			   le pieton peut s'echapper */
double rend;		/* distance de l'extremite de la barriere, + 10 % */

void compute_barrier ()
{
int i;
State *e = barrier.e;
	phib = acos (v2/v1);
	barrier.n = 1;
	/* sur la barriere la norme de (p,q) est indifferente */
	e[0].x = l*cos(phib);
	e[0].y = l*sin(phib);
	e[0].p = cos(phib);
	e[0].q = sin(phib);
	barrier.t[0] = 0;
	barrier.u[0] = 0;
	/* q x - p y change de signe pour t = 2 pi - 2 phi */
	backward (&barrier, 1, 2*pi-2*phib);
	for (i=1; i<barrier.n; i++)
		if (e[i].y < 0)
		{
			xcross = e[i].x;
			barrier.n = i+1;
			break;
		}
	i = barrier.n-1;
	rend = 1.1*sqrt (e[i].x*e[i].x+e[i].y*e[i].y);
}

double cross (State a, State b, State c)
{
	return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
}

State mirror (State e, int side)
{
	e.y *= side;
	e.q *= side;
	return e;
}

/* Le segment a-b coupe-t-il la barriere de gauche ? */
int crosses_barrier (State a, State b)
{
int i;
State c, d;
	for (i=1; i<barrier.n; i++)
	{
		c = barrier.e[i-1];
		d = barrier.e[i];
		if (cross (a,b,c)*cross (a,b,d) < 0 && cross (c,d,a)*cross (c,d,b) < 0)
			return 1;
	}
	return 0;
}

#define OPTIMAL 0
#define DOUBTFUL 1
#define BEYOND 2
#define WRONGSIDE 3

/* La trajectoire est-elle optimale ?
   BEYOND : elle traverse la barriere, le pieton ne se laissera pas faire.
   WRONGSIDE : la voiture tourne le dos au pieton, l'autre sens est meilleur.
   DOUBTFUL : elle passe juste derriere la voiture, pres de l'extremite de la
   barriere ; le pieton peut parfois y gagner du temps en rejoignant la zone
   protegee par la barriere. (Critere approche, un peu trop prudent.) */
int status (Traj *tr, int side)
{
int i, res = OPTIMAL;
State a, b;
	for (i=1; i<tr->n; i++)
	{
		a = mirror (tr->e[i-1], side);
		b = mirror (tr->e[i], side);
		if (b.y < -1e-9) return WRONGSIDE;
		/* ligne droite : elle sort par le croisement des barrieres */
		if (xcross > 0 && b.x > xcross && fabs (b.y) < 1e-9) return BEYOND;
		if (crosses_barrier (a, b)) return BEYOND;
		if (b.x < 0 && b.x*b.x+b.y*b.y < rend*rend) res = DOUBTFUL;
	}
	return res;
}

/* ------------------------------------------------------------------ */
/* Affichage                                                           */

int graph = 1;
double vx, vy, vsize;			/* vue : coin inferieur gauche, cote */

int graphx (double x) { return MARGIN+(int)(SIZE*(x-vx)/vsize); }
int graphy (double y) { return MARGIN+SIZE-(int)(SIZE*(y-vy)/vsize); }

void segment (double x1, double y1, double x2, double y2)
{
	if (fabs (x1-vx) > 3*vsize || fabs (y1-vy) > 3*vsize) return;
	line (graphx(x1), graphy(y1), graphx(x2), graphy(y2));
}

void rotation (double rho, double *px, double *py)
{
double x = *px, y = *py;
	*px = x*cos(rho) - y*sin(rho);
	*py = x*sin(rho) + y*cos(rho);
}

/* Trajectoires dans le plan, la voiture partant de (0,0) avec le cap a.
   Voiture en rose, pieton en vert clair. */
void draw_plane (Traj *tr, double a)
{
int i;
double x1 = 0, y1 = 0, x2, y2, nx, ny, mx, my, h, u;
	x2 = tr->e[tr->n-1].x;
	y2 = tr->e[tr->n-1].y;
	rotation (a, &x2, &y2);
	setcolor (12);
	circle (graphx(x1), graphy(y1), 5);
	setcolor (10);
	circle (graphx(x2), graphy(y2), 5);
	for (i=tr->n-1; i>0; i--)
	{
		h = tr->t[i]-tr->t[i-1];
		u = tr->u[i];
		nx = x1+h*v1*cos(a+u*h/2);
		ny = y1+h*v1*sin(a+u*h/2);
		a += u*h;
		mx = tr->e[i-1].x;
		my = tr->e[i-1].y;
		rotation (a, &mx, &my);
		mx += nx;
		my += ny;
		setcolor (12);
		segment (x1, y1, nx, ny);
		setcolor (10);
		segment (x2, y2, mx, my);
		x1 = nx;
		y1 = ny;
		x2 = mx;
		y2 = my;
	}
	setcolor (12);
	circle (graphx(x1), graphy(y1), (int)(SIZE*l/vsize));
}

/* Trace une trajectoire optimale et sa symetrique dans le repere de la
   voiture, en s'arretant la ou elle cesse d'etre optimale */
void draw_optimal (Traj *tr, int color)
{
int i;
State a, b;
	setcolor (color);
	for (i=1; i<tr->n; i++)
	{
		a = tr->e[i-1];
		b = tr->e[i];
		if (b.y < 0 || crosses_barrier (a, b)) break;
		if (xcross > 0 && b.x > xcross) break;
		if (b.x < 0 && b.x*b.x+b.y*b.y < rend*rend) break;
		segment (a.x, a.y, b.x, b.y);
		segment (a.x, -a.y, b.x, -b.y);
	}
}

/* Familles de trajectoires optimales dans le repere de la voiture :
   bleu clair = ligne droite puis virage, jaune = capture en virage,
   rouge = barriere, blanc = cible */
void draw_field ()
{
static Traj tr;
int i;
double s;
	vx = -6;
	vy = -6;
	vsize = 12;
	cleardevice ();
	for (s=0; l+(v1-v2)*s<12; s+=0.5/(v1-v2))
	{
		traj (&tr, 1, s, 2*pi);
		draw_optimal (&tr, 9);
	}
	for (i=1; i<8; i++)
	{
		s = phib*i/8;
		traj (&tr, 1, -s, 2*pi-2*s);
		draw_optimal (&tr, 14);
	}
	setcolor (4);
	for (i=1; i<barrier.n; i++)
	{
		segment (barrier.e[i-1].x, barrier.e[i-1].y, barrier.e[i].x, barrier.e[i].y);
		segment (barrier.e[i-1].x, -barrier.e[i-1].y, barrier.e[i].x, -barrier.e[i].y);
	}
	setcolor (15);
	circle (graphx(0), graphy(0), (int)(SIZE*l/vsize));
	line (graphx(0), graphy(0), graphx(0)+15, graphy(0));
}

/* ------------------------------------------------------------------ */
/* Resolution                                                          */

double ecart (Traj *tr, int side, double s, double t, double x0, double y0,
	      double *ex, double *ey)
{
	traj (tr, side, s, t);
	*ex = tr->e[tr->n-1].x-x0;
	*ey = tr->e[tr->n-1].y-y0;
	return sqrt (*ex**ex+*ey**ey);
}

int valid (double s, double t)
{
	return s > -phib && s < 60/(v1-v2) && t >= 0 && t <= 2*pi+(s<0 ? 2*s : 0);
}

/* Methode de Newton amortie : cherche s et t pour que la trajectoire parte de
   (x0,y0). Si show, affiche les trajectoires successives (cap initial a).
   Renvoie 1 en cas de succes. */
int newton (Traj *tr, int side, double x0, double y0, double *ps, double *pt,
	    int show, double a)
{
double s = *ps, t = *pt, e, ex, ey, e1, ax, ay, bx, by, d, ds, dtt, k, h = 1e-5;
int it;
	if (!valid (s, t)) return 0;
	for (it=0; it<50; it++)
	{
		e = ecart (tr, side, s, t, x0, y0, &ex, &ey);
		if (show)
		{
			printf ("iteration %d : ", it);
			if (s >= 0) printf ("droite=%.5f", s);
			else printf ("phi=%.5f", -s);
			printf (" virage=%.5f temps=%.5f ecart=%.2e\n",
				t, tr->t[tr->n-1], e);
			fflush (stdout);
			if (graph)
			{
				cleardevice ();
				draw_plane (tr, a);
				usleep (700000);
			}
		}
		if (e < 1e-8)
		{
			*ps = s;
			*pt = t;
			return 1;
		}
		/* matrice jacobienne par differences finies */
		ds = s < 0 && s > -2*h ? -h : h;
		ecart (tr, side, s+ds, t, x0, y0, &ax, &ay);
		ax = (ax-ex)/ds;
		ay = (ay-ey)/ds;
		dtt = t > h ? -h : h;
		ecart (tr, side, s, t+dtt, x0, y0, &bx, &by);
		bx = (bx-ex)/dtt;
		by = (by-ey)/dtt;
		d = ax*by-ay*bx;
		if (fabs (d) < 1e-12) return 0;
		ds = -(ex*by-ey*bx)/d;
		dtt = -(ax*ey-ay*ex)/d;
		/* on reduit le pas tant que l'ecart ne diminue pas */
		for (k=1; k>1e-4; k/=2)
		{
			if (!valid (s+k*ds, t+k*dtt)) continue;
			e1 = ecart (tr, side, s+k*ds, t+k*dtt, x0, y0, &ax, &ay);
			if (e1 < e) break;
		}
		if (k <= 1e-4) return 0;
		s += k*ds;
		t += k*dtt;
	}
	return 0;
}

/* Cherche la meilleure trajectoire partant de (x0,y0), avec plusieurs points
   de depart et les deux sens de virage. Les equations peuvent avoir plusieurs
   solutions. On retient la plus rapide parmi celles qui ne traversent pas la
   barriere ; a defaut, la plus rapide ou le pieton fuit vraiment devant la
   voiture, et non vers elle. Renvoie le temps de capture, ou -1 s'il n'y a pas de poursuite directe. *pside, *ps, *pt : solution ;
   *ps0, *pt0 : point de depart qui y conduit. */
double solve (Traj *tr, double x0, double y0, int *pside, double *ps, double *pt,
	      double *ps0, double *pt0)
{
double s, t, s0, t0, d, best = -1, T;
int side, i, j, st, rank, bestrank = 3;
	d = sqrt (x0*x0+y0*y0);
	for (side=1; side>=-1; side-=2)
	for (i=0; i<6; i++)
	for (j=0; j<8; j++)
	{
		if (i < 4) s0 = (0.2+0.4*i)*d/(v1-v2);
		else s0 = -phib*(i-3)/3;
		t0 = 0.3+j*0.8;
		s = s0;
		t = t0;
		if (!newton (tr, side, x0, y0, &s, &t, 0, 0)) continue;
		T = tr->t[tr->n-1];
		st = status (tr, side);
		if (st == OPTIMAL || st == DOUBTFUL) rank = 0;
		else if (st == BEYOND && s >= 0 && l+(v1-v2)*s-v2*t > 0) rank = 1;
		else rank = 2;
		if (rank > bestrank || (rank == bestrank && T >= best-1e-6)) continue;
		best = T;
		bestrank = rank;
		*pside = side;
		*ps = s;
		*pt = t;
		*ps0 = s0;
		*pt0 = t0;
	}
	return best;
}

/* ------------------------------------------------------------------ */

/* Temps exact de la poursuite directe (formule geometrique) : virage puis
   tangente, de longueur D ; (D-l)/(v1-v2). -1 si elle ne s'applique pas. */
double exact1 (double x, double y)
{
double d2 = x*x+(y-1)*(y-1), r, alpha, t;
	if (d2 < 1) return -1;
	r = sqrt (d2-1);
	alpha = atan2 (y-1,x)-atan2 (r,1)+pi/2;
	while (alpha < -1e-9) alpha += 2*pi;
	while (alpha >= 2*pi-1e-9) alpha -= 2*pi;
	t = (alpha+r-l)/(v1-v2);
	return v1*t < alpha ? -1 : t;
}

double exact (double x, double y)
{
double a = exact1 (x, y), b = exact1 (x, -y);
	if (a < 0) return b;
	if (b < 0) return a;
	return a < b ? a : b;
}

void tests ()
{
static Traj tr;
double x, y, c, e, h, s, t, s0, t0, em = 0, hm = 0;
int i, side, n = 0, bad = 0;
	for (x=-5; x<=5; x+=1.25)
	for (y=-5; y<=5; y+=1.25)
	{
		if (x*x+y*y <= l*l) continue;
		e = exact (x, y);
		if (e < 0) continue;
		c = solve (&tr, x, y, &side, &s, &t, &s0, &t0);
		n++;
		if (c < 0 || fabs (c-e) > 1e-4)
		{
			printf ("(%g,%g) : calcul %.5f, formule %.5f\n", x, y, c, e);
			bad++;
			continue;
		}
		em = fmax (em, fabs (c-e));
		traj (&tr, side, s, t);
		for (i=1; i<tr.n; i++)
		{
			h = fabs (hamiltonian (tr.e[i], tr.u[i]));
			hm = fmax (hm, h);
			/* la commande doit etre celle que dictent les adjoints */
			if (tr.u[i]*(tr.e[i].q*tr.e[i].x-tr.e[i].p*tr.e[i].y) < -1e-6)
			{
				printf ("(%g,%g) : commande incoherente\n", x, y);
				bad++;
				break;
			}
		}
	}
	if (hm > 1e-6) bad++;
	e = sqrt (1-v2*v2)+v2*asin (v2)-1;
	if ((xcross > 0) != (l < e)) bad++;
	printf ("Verifications : %d positions, ecart maximal avec la formule %.1e, "
		"|H| maximal %.1e\n", n, em, hm);
	printf ("Critere d'Isaacs : l=%g, seuil=%.4f ; les barrieres %s\n", l, e,
		xcross > 0 ? "se coupent" : "ne se coupent pas");
	printf ("%s\n", bad ? "ECHEC" : "OK");
	if (bad) exit (2);
}

void pause_enter (char *s)
{
char buf[100];
	printf ("%s. Entree : suite\n", s);
	fflush (stdout);
	if (fgets (buf, sizeof(buf), stdin) == NULL) buf[0] = 0;
}

void chauffeur (double x, double y, double a)
{
static Traj tr;
double xr, yr, T, s, t, s0, t0;
int side, st;
	/* position relative dans le repere de la voiture */
	xr = x;
	yr = y;
	rotation (-a, &xr, &yr);

	if (xcross > 0)
		printf ("Les barrieres se coupent : le pieton peut s'echapper "
			"s'il n'est pas entre elles\n");
	if (graph)
	{
		draw_field ();
		pause_enter ("Trajectoires optimales dans le repere de la voiture");
	}
	printf ("\nPieton en (%g,%g), cap de la voiture %g degres\n", x, y, a*180/pi);
	if (x*x+y*y <= l*l)
	{
		printf ("Capture immediate\n");
		return;
	}
	T = solve (&tr, xr, yr, &side, &s, &t, &s0, &t0);
	if (T < 0)
	{
		printf ("Pas de poursuite directe possible depuis cette position :\n"
			"la voiture doit d'abord s'eloigner. Voir chauffeur_isaacs.\n");
		return;
	}
	vsize = 2*(sqrt (x*x+y*y)+v2*T+1);
	vx = -vsize/2;
	vy = -vsize/2;
	newton (&tr, side, xr, yr, &s0, &t0, 1, a);
	traj (&tr, side, s, t);

	printf ("\nVirage a fond a %s pendant %.3f, puis ", side > 0 ? "gauche" : "droite", t);
	if (s >= 0) printf ("ligne droite pendant %.3f\n", s);
	else printf ("capture en virage (phi = %.1f degres)\n", -s*180/pi);
	printf ("Adjoints initiaux : p=%.5f q=%.5f\n", tr.e[tr.n-1].p, tr.e[tr.n-1].q);
	st = status (&tr, side);
	switch (st)
	{
		case OPTIMAL:
			printf ("Temps de capture : %.3f\n", T);
			break;
		case DOUBTFUL:
			printf ("Temps de capture : %.3f, ou davantage\n"
				"ATTENTION : la trajectoire passe juste derriere la voiture, ou la poursuite\n"
				"directe n'est pas toujours optimale. Verifier avec chauffeur_isaacs.\n", T);
			break;
		default:
			printf ("ATTENTION : cette trajectoire n'est pas optimale.\n");
			if (xcross > 0)
				printf ("Le pieton est hors des barrieres : il peut s'echapper.\n");
			else if (st == BEYOND && s >= 0 && l+(v1-v2)*s-v2*t > 0)
				printf ("Elle traverse la barriere : la poursuite directe prendrait %.3f, mais le\n"
					"pieton peut tenir plus longtemps. La voiture doit d'abord s'eloigner :\n"
					"voir chauffeur_isaacs.\n", T);
			else
				printf ("Le pieton est trop pres du cote de la voiture pour etre poursuivi\n"
					"directement : elle doit d'abord s'eloigner. Voir chauffeur_isaacs.\n");
			break;
	}
	if (graph) pause_enter ("Voiture en rose, pieton en vert");
}

void usage ()
{
	fprintf (stderr,
"chauffeur [-n] [-t] [-w v2] [-l l] [-x x] [-y y] [-a angle]\n"
"  -n  sans affichage graphique\n"
"  -t  verifications\n"
"  -w  vitesse du pieton (0 <= v2 < 1, celle de la voiture est 1)\n"
"  -l  rayon de capture (le rayon de braquage est 1)\n"
"  -x -y  position initiale du pieton, la voiture etant en (0,0)\n"
"  -a  cap initial de la voiture en degres (0 = axe des x)\n");
	exit (1);
}

int main (int argc, char **argv)
{
int c, test = 0, driver = HERCMONO, mode = HERCMONOHI;
double x = -3, y = 1, a = 0;
	while ((c = getopt (argc, argv, "ntw:l:x:y:a:")) != -1)
		switch (c)
		{
			case 'n': graph = 0; break;
			case 't': test = 1; break;
			case 'w': v2 = atof (optarg); break;
			case 'l': l = atof (optarg); break;
			case 'x': x = atof (optarg); break;
			case 'y': y = atof (optarg); break;
			case 'a': a = atof (optarg)*pi/180; break;
			default: usage ();
		}
	if (v2 < 0 || v2 >= v1 || l <= 0) usage ();
	printf ("Chauffeur homicide : v1=%g v2=%g l=%g\n", v1, v2, l);
	compute_barrier ();
	if (test) tests ();
	if (graph && getenv ("DISPLAY") == NULL)
	{
		printf ("DISPLAY non defini : pas d'affichage graphique\n");
		graph = 0;
	}
	if (graph) initgraph (&driver, &mode, "");
	chauffeur (x, y, a);
	if (graph) restorecrtmode ();
	return 0;
}
