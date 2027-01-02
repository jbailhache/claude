/*
 * Jeu du chauffeur homicide de Rufus Isaacs : resolution par les adjoints,
 * en remontant le temps depuis la capture.
 *
 * build : cc -O2 -o chauffeur chauffeur.c game.c animation.c input.c graphics.c -lX11 -lm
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
 *    pris directement, la voiture doit d'abord s'eloigner.
 *
 * Manoeuvre d'eloignement (pieton a gauche de la voiture) : la voiture braque
 * a droite, a l'oppose du pieton, qui court vers elle pour rester dans la zone
 * protegee. Cette zone est limitee par la barriere puis, depuis l'extremite de
 * celle-ci jusqu'a l'axe derriere la voiture, par la ligne equivoque. Sur elle
 * la valeur est continue mais pas les adjoints : (p1,q1) pour la poursuite
 * directe au dehors, (p2,q2) au dedans, avec
 *	H(p2,q2) = 0	et	q2 x - p2 y = 0	(la voiture change de commande)
 * d'ou (p2,q2) = -(x,y)/r / (-v1 x/r - v2) ; la continuite de la valeur impose
 * a la ligne d'etre perpendiculaire a (p2-p1,q2-q1), ce qui permet de la
 * tracer. Si la voiture a le pieton exactement derriere elle avant d'atteindre
 * la ligne, elle s'eloigne tout droit sur l'axe, puis fait demi-tour.
 *
 * Pieton tout pres du cote de la cible : la course precedente le ferait passer
 * par la cible. Il la contourne au plus pres : il rejoint le cercle
 * tangentiellement, le longe (sa vitesse radiale y est nulle :
 * v2 cos(psi-theta) = v1 cos theta, theta = angle polaire) et le quitte en un
 * point A, celui ou une des trajectoires d'eloignement est tangente au cercle.
 * La voiture braque toujours a l'oppose. Pour l > sqrt(1-v2^2) la meme chose se
 * produit pres de l'endroit ou la barriere sort de la cible, avec une poursuite
 * directe en virage au lieu de l'eloignement : la voiture braque vers le pieton.
 *
 * Pieton lent, grand rayon : si l/v2 > 2 pi - 2 phi (fin de la barriere), la
 * zone ou la voiture s'eloigne est bordee ensuite par une ligne de
 * commutation. Sur une trajectoire de capture en virage d'angle phi, q x - p y
 * s'annule pour t = 2 pi - 2 phi, le pieton courant alors droit vers la
 * voiture ; auparavant la voiture braque donc a l'oppose, sans saut de (p,q).
 * Le point correspondant est a la distance
 *	r = 2 sin phi - l + v2 (2 pi - 2 phi)
 * dans la direction pi - phi. Pour t = l/v2 toutes les captures en virage
 * passent par un meme point, d'ou part la ligne equivoque. Ces lignes peuvent
 * aussi s'arreter sur la cible.
 * r est maximal au bout de la barriere : si l >= sin phi + v2 (pi - phi) pour
 * cos phi = v2/v1, la voiture n'a jamais a s'eloigner et la poursuite directe
 * est partout optimale.
 *
 * Il reste dans tous les cas 2 inconnues, determinees par la position initiale
 * (x0,y0) avec la methode de Newton : on affiche les trajectoires successives.
 *  - poursuite directe : s (ou phi) et t ;
 *  - eloignement : s = position sur la commutation, la ligne
 *    equivoque puis l'axe, et t = duree du virage a l'oppose du pieton ;
 *  - contournement : s = duree du parcours le long du cercle, t = duree du
 *    virage qui le precede.
 */

#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <unistd.h>
#include "graphics.h"
#include "animation.h"
#include "input.h"
#include "game.h"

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
	int i0;			/* debut de la partie a controler par status() */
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
/* en ligne droite la formule est exacte : de grands pas suffisent */
int i, n = (int)ceil (T/(u == 0 ? 0.25 : dt)-1e-9);
	for (i=0; i<n && tr->n<MAXPTS; i++)
	{
		tr->e[tr->n] = rk4 (tr->e[tr->n-1], u, -T/n);
		tr->t[tr->n] = tr->t[tr->n-1] + T/n;
		tr->u[tr->n] = u;
		tr->n++;
	}
}

/* Trajectoire directe se terminant par la capture, pieton du cote side
   (+1 gauche, -1 droite).
   s >= 0 : ligne droite finale de duree s ; s < 0 : capture en virage,
   sous l'angle phi = -s. t = duree du virage. */
void traj_direct (Traj *tr, int side, double s, double t)
{
double phi = s < 0 ? -s : 0, r;
	/* infini au bord de la partie utile (barriere) : seule la direction compte */
	r = 1/fmax (v1*cos(phi)-v2, 1e-7);
	tr->n = 1;
	tr->i0 = 1;
	tr->e[0].x = l*cos(phi);
	tr->e[0].y = side*l*sin(phi);
	tr->e[0].p = r*cos(phi);
	tr->e[0].q = side*r*sin(phi);
	tr->t[0] = 0;
	tr->u[0] = 0;
	if (s > 0) backward (tr, 0, s);
	backward (tr, side, t);
}

/* Virage a gauche (duree alpha) puis tangente (duree s) menant a la capture
   d'un pieton fuyant devant la voiture, par la geometrie : la longueur totale
   D = alpha + tangente verifie D - l = (v1-v2) * temps. Renvoie le temps,
   ou -1 si cette poursuite n'existe pas. */
double tangent (double x, double y, double *ps, double *palpha)
{
double d2 = x*x+(y-1)*(y-1), r, alpha, t;
	if (d2 < 1) return -1;
	r = sqrt (d2-1);
	alpha = atan2 (y-1,x)-atan2 (r,1)+pi/2;
	while (alpha < -1e-9) alpha += 2*pi;
	while (alpha >= 2*pi-1e-9) alpha -= 2*pi;
	if (alpha < 0) alpha = 0;
	t = (alpha+r-l)/(v1-v2);
	*palpha = alpha;
	*ps = t-alpha;
	return *ps < 0 ? -1 : t;
}

/* ------------------------------------------------------------------ */
/* Barriere et ligne equivoque (cote gauche)                           */

Traj barrier;		/* points 0 a nb-1 : barriere ; nb a nf-1 : ligne de
			   commutation ; ensuite : ligne equivoque */
int nb, nf;
int nozone = 0;		/* 1 si la poursuite directe est partout optimale */
double scom;		/* variation de t sur la commutation, 0 si elle n'existe pas */
int swerve = 0;		/* 1 si le bord de la zone d'eloignement a ete construit */
double sline;		/* idem + longueur de la ligne equivoque */
double smax;		/* idem + portion de l'axe jusqu'a la cible */
#define HL 0.005		/* pas le long de la ligne */
double xcross = -1;	/* > 0 : les deux barrieres se coupent en (xcross,0),
			   le pieton peut s'echapper */

/* Direction de la ligne equivoque en (x,y), dans le sens de (*dx,*dy) */
int line_dir (double x, double y, double *dx, double *dy)
{
double r, c, s, alpha, nx, ny, d;
	if (tangent (x, y, &s, &alpha) < 0) return 0;
	r = sqrt (x*x+y*y);
	/* normale (p2-p1,q2-q1), multipliee par c qui est nul sur la barriere */
	c = -v1*x/r-v2;
	nx = -x/r-c*cos(alpha)/(v1-v2);
	ny = -y/r-c*sin(alpha)/(v1-v2);
	d = sqrt (nx*nx+ny*ny);
	if (d < 1e-9) return 0;
	if (-ny**dx+nx**dy < 0) d = -d;
	*dx = -ny/d;
	*dy = nx/d;
	return 1;
}

/* Point de la ligne de commutation pour une capture sous l'angle phi */
State switch_state (double phi)
{
State e;
double r = 2*sin(phi)-l+v2*(2*pi-2*phi), m;
	m = 1/fmax (v1*cos(phi)-v2, 1e-7);
	e.x = -r*cos(phi);
	e.y = r*sin(phi);
	e.p = m*cos(phi);
	e.q = -m*sin(phi);
	return e;
}

/* Prolonge la barriere par la ligne de commutation. Renvoie 1 s'il faut
   continuer par la ligne equivoque, 0 si on arrive sur la cible. */
int compute_switch ()
{
double a = 0, b = phib, c;
int i, n;
	nf = nb;
	scom = 0;
	if (v2*(2*pi-2*phib) >= l) return 1;
	/* angle phi pour lequel r = l */
	if (v2*pi >= l) b = 0;
	while (b-a > 1e-13)
	{
		c = (a+b)/2;
		if (sin(c)+v2*(pi-c) > l) b = c;
		else a = c;
	}
	/* angle phi pour lequel 2 pi - 2 phi = l/v2 */
	c = v2*2*pi > l ? pi-l/v2/2 : -1;
	if (c > b) b = c;
	scom = 2*(phib-b);
	n = (int)ceil (scom/dt);
	for (i=1; i<=n; i++) barrier.e[nf++] = switch_state (phib-scom*i/n/2);
	barrier.n = nf;
	barrier.t[nf-1] = 0;
	sline = smax = scom;
	return c == b;
}

/* Prolonge la barriere ou la ligne de commutation par la ligne equivoque, jusqu'a l'axe y = 0
   ou jusqu'a la cible */
void compute_line ()
{
State *e = barrier.e, a, b;
double dx, dy, k, d;
int n = barrier.n, hit = 0;
	a = e[n-1];
	dx = a.x-e[n-2].x;
	dy = a.y-e[n-2].y;
	if (scom > 0)
	{
		/* ce point est sur le cercle de braquage : on s'en ecarte a peine */
		d = sqrt (a.x*a.x+(a.y-1)*(a.y-1));
		a.x *= (1+1e-9)/d;
		a.y = 1+(a.y-1)*(1+1e-9)/d;
		e[n-1] = a;
	}
	while (n < MAXPTS)
	{
		b = a;
		if (!line_dir (a.x, a.y, &dx, &dy)) return;
		if (!line_dir (a.x+HL/2*dx, a.y+HL/2*dy, &dx, &dy)) return;
		b.x += HL*dx;
		b.y += HL*dy;
		k = 1;
		if (b.x*b.x+b.y*b.y < l*l)	/* dernier point : sur la cible */
		{
			d = 0;
			while (k-d > 1e-12)
			{
				b.x = a.x+(k+d)/2*HL*dx;
				b.y = a.y+(k+d)/2*HL*dy;
				if (b.x*b.x+b.y*b.y > l*l) d = (k+d)/2;
				else k = (k+d)/2;
			}
			hit = 1;
		}
		else if (b.y <= 0)	/* dernier point : exactement sur l'axe */
		{
			k = a.y/(a.y-b.y);
			b.x = a.x+k*(b.x-a.x);
			b.y = 0;
		}
		e[n] = b;
		barrier.t[n] = barrier.t[n-1]+k*HL;	/* ici : longueur */
		n++;
		if (hit || b.y == 0) break;
		a = b;
	}
	if (n >= MAXPTS) return;
	sline = smax = scom+barrier.t[n-1]-barrier.t[nf-1];
	if (!hit)
	{
		if (b.x > -l) return;
		smax = sline-l-b.x;
	}
	barrier.n = n;
	swerve = 1;
}

/* Point de la ligne equivoque a la distance s de son debut */
State line_point (double s)
{
State a, b;
int i = (int)(s/HL);
double k;
	if (i > barrier.n-nf-1) i = barrier.n-nf-1;
	a = barrier.e[nf-1+i];
	b = barrier.e[nf+i];
	k = (s-i*HL)/(barrier.t[nf+i]-barrier.t[nf-1+i]);
	a.x += k*(b.x-a.x);
	a.y += k*(b.y-a.y);
	return a;
}

/* Etat au point s du bord de la zone d'eloignement, cote interieur (le pieton
   etant a gauche) ; *ps1, *pt1 = poursuite directe qui suit, *pT = sa duree */
State edge_state (double s, double *ps1, double *pt1, double *pT)
{
State e;
double r, m;
	if (s < scom || barrier.n == nf)	/* ligne de commutation */
	{
		m = phib-(s < scom ? s : scom)/2;
		*ps1 = -m;
		*pt1 = *pT = 2*pi-2*m;
		return switch_state (m);
	}
	e = line_point ((s < sline ? s : sline)-scom);
	*pT = tangent (e.x, e.y, ps1, pt1);
	r = sqrt (e.x*e.x+e.y*e.y);
	m = -v1*e.x/r-v2;
	if (m < 1e-9) m = 1e-9;
	e.p = -e.x/r/m;
	e.q = -e.y/r/m;
	return e;
}

/* Trajectoire comprenant une manoeuvre d'eloignement : virage de duree t a
   l'oppose du pieton, eventuellement ligne droite le pieton etant juste
   derriere, puis poursuite directe a partir de la ligne equivoque.
   Si !full la poursuite directe n'est pas detaillee (calcul plus rapide). */
void traj_swerve (Traj *tr, int side, double s, double t, int full)
{
State e;
double s1, t1, T;
int n;
	e = edge_state (s, &s1, &t1, &T);
	e.y *= side;
	e.q *= side;
	if (full) traj_direct (tr, side, s1, t1);
	else
	{
		tr->n = 1;
		tr->t[0] = T;
		tr->u[0] = 0;
		tr->e[0] = e;
	}
	/* saut des adjoints sur la ligne equivoque */
	n = tr->n;
	tr->e[n] = e;
	tr->t[n] = tr->t[n-1];
	tr->u[n] = 0;
	tr->n++;
	tr->i0 = tr->n;
	if (s > sline) backward (tr, 0, (s-sline)/(v1-v2));
	backward (tr, -side, t);
}

/* Contournement de la cible */

/* Parcours du cercle de capture suivi d'une trajectoire tangente au cercle au
   point A. hugs[0] : la voiture braque a droite et la suite est un eloignement ;
   hugs[1] : elle braque a gauche et la suite est une capture en virage. */
typedef struct
{
	int ok;			/* 1 si ce cas existe */
	int u;			/* commande de la voiture, pieton a gauche */
	double s, t;		/* parametres de la trajectoire jusqu'a A */
	double th;		/* angle polaire de A */
	double T;		/* temps de capture depuis A */
	double hmax;		/* duree maximale du parcours du cercle */
} Hug;
Hug hugs[2];

/* d theta/dt du pieton longeant le cercle. *ppsi = sa direction : il resiste
   au mouvement que la voiture lui impose. */
double slide (double th, int u, double *ppsi)
{
double c = v1*cos(th)/v2;
	c = c > 1 ? 1 : c < -1 ? -1 : c;
	*ppsi = th+u*acos (c);
	return (v1*sin(th)+u*v2*sqrt (1-c*c))/l - u;
}

/* Etat sur le cercle ; les adjoints ont la direction psi et H = 0 */
State slide_state (double th, int u, int side)
{
State e;
double psi, m;
	slide (th, u, &psi);
	e.x = l*cos(th);
	e.y = l*sin(th);
	m = -1/((-v1+u*e.y)*cos(psi)-u*e.x*sin(psi)+v2);
	e.p = m*cos(psi);
	e.q = m*sin(psi);
	e.y *= side;
	e.q *= side;
	return e;
}

double slide_back (double th, int u, double h)
{
double a, b, c, d, psi;
	a = slide (th, u, &psi);
	b = slide (th-h/2*a, u, &psi);
	c = slide (th-h/2*b, u, &psi);
	d = slide (th-h*c, u, &psi);
	return th-h/6*(a+2*b+2*c+d);
}

double radial (State e, double u)
{
State d = deriv (e, u);
	return e.x*d.x+e.y*d.y;
}

/* Distance minimale a la voiture pendant le virage u de la trajectoire s ;
   *pt = duree du virage apres ce point, *pe = etat. 1e9 s'il n'y en a pas,
   le pieton ne s'approchant pas de la voiture */
double closest (int u, double s, double *pt, State *pe)
{
static Traj tr;
int i;
double a, b, c;
State e;
	if (u < 0) traj_swerve (&tr, 1, s, 0, 0);
	else traj_direct (&tr, 1, s, 0);
	i = tr.n;
	c = tr.t[i-1];
	backward (&tr, u, u < 0 ? pi : fmin (2*pi+2*s, v2*2*pi < l ? 2*pi : l/v2));
	for (; i<tr.n; i++)
		if (radial (tr.e[i-1], u) > 0 && radial (tr.e[i], u) <= 0) break;
	if (i >= tr.n) return 1e9;
	a = 0;
	b = tr.t[i]-tr.t[i-1];
	while (b-a > 1e-13)
	{
		e = rk4 (tr.e[i-1], u, -(a+b)/2);
		if (radial (e, u) > 0) a = (a+b)/2;
		else b = (a+b)/2;
	}
	*pt = tr.t[i-1]-c+a;
	*pe = e;
	return sqrt (e.x*e.x+e.y*e.y);
}

/* Cherche la trajectoire tangente au cercle */
void compute_hug (Hug *g, int u)
{
double a, b, c, d, th, s1, t1, end = phib;
State e;
int i;
	g->ok = 0;
	g->u = u;
	if (!swerve || v2 == 0) return;
	if (l*l > 1-v2*v2)
	{
		/* la barriere commence a l'interieur de la cible : angle auquel
		   elle en sort, par interpolation */
		for (i=1; i<nb; i++)
		{
			e = barrier.e[i];
			if (e.x*e.x+e.y*e.y > l*l) break;
		}
		if (i == nb) return;
		c = sqrt (barrier.e[i-1].x*barrier.e[i-1].x+barrier.e[i-1].y*barrier.e[i-1].y);
		d = sqrt (e.x*e.x+e.y*e.y);
		end = atan2 (barrier.e[i-1].y, barrier.e[i-1].x);
		end += (l-c)/(d-c)*(atan2 (e.y, e.x)-end);
	}
	else if (u > 0) return;
	a = u < 0 ? 1e-3 : -1e-3;
	b = u < 0 ? smax : -phib+1e-6;
	if (closest (u, a, &g->t, &e) < l) return;
	for (i=0; i<60; i++)
	{
		c = (a+b)/2;
		d = closest (u, c, &g->t, &e);
		if (d > l) a = c;
		else b = c;
	}
	if (closest (u, a, &g->t, &e) > l+1e-6) return;
	g->s = a;
	g->th = atan2 (e.y, e.x);
	if (u > 0) g->T = g->t;
	else
	{
		edge_state (a, &s1, &t1, &g->T);
		g->T += g->t;
		if (a > sline) g->T += (a-sline)/(v1-v2);
	}
	/* on remonte jusqu'a la limite du domaine ou ce parcours est utile */
	g->hmax = 0;
	for (th=g->th; u*th<u*end && g->hmax<2*pi; g->hmax+=dt/10)
		th = slide_back (th, u, dt/10);
	g->ok = 1;
}

/* Trajectoire avec contournement : virage de duree t jusqu'au cercle, parcours
   du cercle pendant s, puis suite a partir de A */
void traj_hug (Traj *tr, Hug *g, int side, double s, double t, int full)
{
int i, n = (int)ceil (s/dt-1e-9);
double th = g->th;
	if (!full)
	{
		tr->n = 1;
		tr->e[0] = slide_state (th, g->u, side);
		tr->t[0] = g->T;
		tr->u[0] = 0;
	}
	else if (g->u < 0) traj_swerve (tr, side, g->s, g->t, 1);
	else traj_direct (tr, side, g->s, g->t);
	for (i=0; i<n && tr->n<MAXPTS; i++)
	{
		th = slide_back (th, g->u, s/n);
		tr->e[tr->n] = slide_state (th, g->u, side);
		tr->t[tr->n] = tr->t[tr->n-1]+s/n;
		tr->u[tr->n] = g->u*side;
		tr->n++;
	}
	tr->i0 = tr->n;
	backward (tr, g->u*side, t);
}

#define DIRECT 0
#define SWERVE 1
#define HUG 2		/* HUG et HUG+1 : hugs[0] et hugs[1] */

void traj (Traj *tr, int kind, int side, double s, double t)
{
	if (kind >= HUG) traj_hug (tr, &hugs[kind-HUG], side, s, t, 1);
	else if (kind == SWERVE) traj_swerve (tr, side, s, t, 1);
	else traj_direct (tr, side, s, t);
}

void compute_barrier ()
{
int i;
State *e = barrier.e;
	xcross = -1;
	swerve = 0;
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
	nb = barrier.n;
	nf = nb;
	nozone = xcross < 0 && l >= sin(phib)+v2*(pi-phib)-1e-6;
	if (xcross < 0 && !nozone)
	{
		if (compute_switch ()) compute_line ();
		else swerve = 1;
		if (!swerve) barrier.n = nf = nb;
	}
	compute_hug (&hugs[0], -1);
	compute_hug (&hugs[1], 1);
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

/* Le segment a-b coupe-t-il la ligne formee des n premiers points ? */
int crosses_barrier (State a, State b, int n)
{
int i;
State c, d;
	for (i=1; i<n; i++)
	{
		c = barrier.e[i-1];
		d = barrier.e[i];
		if (fmin (c.x,d.x) > fmax (a.x,b.x) || fmax (c.x,d.x) < fmin (a.x,b.x) ||
		    fmin (c.y,d.y) > fmax (a.y,b.y) || fmax (c.y,d.y) < fmin (a.y,b.y))
			continue;
		if (cross (a,b,c)*cross (a,b,d) < 0 && cross (c,d,a)*cross (c,d,b) < 0)
			return 1;
	}
	return 0;
}

#define OPTIMAL 0
#define BEYOND 1
#define OTHER 2

/* La trajectoire est-elle optimale ?
   BEYOND : poursuite directe qui traverse la barriere ou la ligne equivoque ;
   le pieton ne se laissera pas faire.
   OTHER : elle passe du mauvais cote de l'axe ou par la cible. */
int status (Traj *tr, int kind, int side)
{
/* l'eloignement part de la ligne equivoque : seule la barriere compte */
int i, n = kind == DIRECT || kind == HUG+1 ? barrier.n : nb;
State a, b;
	for (i=tr->i0; i<tr->n; i++)
	{
		a = mirror (tr->e[i-1], side);
		b = mirror (tr->e[i], side);
		if (b.y < -1e-9 || b.x*b.x+b.y*b.y < l*l-1e-7) return OTHER;
		/* braquage vers le pieton alors que q x - p y a change de signe */
		if (kind == HUG+1 && b.q*b.x-b.p*b.y < 0) return OTHER;
		/* ligne droite : elle sort par le croisement des barrieres */
		if (xcross > 0 && b.x > xcross && fabs (b.y) < 1e-9) return BEYOND;
		if (crosses_barrier (a, b, n)) return BEYOND;
	}
	return OPTIMAL;
}

/* Quand le bord de la zone d'eloignement n'a pas pu etre construit, une poursuite directe
   passant juste derriere la voiture n'est peut-etre pas optimale */
int doubtful (Traj *tr)
{
State e = barrier.e[nb-1];
double r2 = 1.21*(e.x*e.x+e.y*e.y);
int i;
	if (swerve || nozone || xcross > 0) return 0;
	for (i=0; i<tr->n; i++)
	{
		e = tr->e[i];
		if (e.x < 0 && e.x*e.x+e.y*e.y < r2) return 1;
	}
	return 0;
}

/* ------------------------------------------------------------------ */
/* Affichage                                                           */

int graph = 1;
double speed = 1;			/* animation : temps du jeu par seconde */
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

/* Derniere trajectoire dessinee par draw_plane, pour l'animation */
double ptt[MAXPTS], px1[MAXPTS], py1[MAXPTS], pcap[MAXPTS], px2[MAXPTS], py2[MAXPTS];
Path path = { 0, ptt, px1, py1, pcap, px2, py2 };

void add_path (double t, double x1, double y1, double a, double x2, double y2)
{
int n = path.n++;
	ptt[n] = t;
	px1[n] = x1;
	py1[n] = y1;
	pcap[n] = a;
	px2[n] = x2;
	py2[n] = y2;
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
	path.n = 0;
	add_path (0, x1, y1, a, x2, y2);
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
		add_path (tr->t[tr->n-1]-tr->t[i-1], x1, y1, a, x2, y2);
	}
	setcolor (12);
	circle (graphx(x1), graphy(y1), (int)(SIZE*l/vsize));
}

/* Repere fixe (croix blanche) : position (x,y) demandee pour le pieton, dans le
   repere de la voiture de cap a */
void draw_target (double x, double y, double a)
{
int px, py;
	rotation (a, &x, &y);
	px = graphx(x);
	py = graphy(y);
	setcolor (15);
	line (px-10, py, px+10, py);
	line (px, py-10, px, py+10);
}

/* Trace une trajectoire optimale et sa symetrique dans le repere de la
   voiture, a partir du point tr->i0 et en s'arretant la ou elle cesse d'etre
   optimale ; n = nombre de points de la barriere a prendre en compte */
void draw_optimal (Traj *tr, int n, int color)
{
int i;
State a, b;
	setcolor (color);
	for (i=tr->i0; i<tr->n; i++)
	{
		a = tr->e[i-1];
		b = tr->e[i];
		if (b.y < 0 || b.x*b.x+b.y*b.y < l*l-1e-7 || crosses_barrier (a, b, n)) break;
		if (xcross > 0 && b.x > xcross) break;
		segment (a.x, a.y, b.x, b.y);
		segment (a.x, -a.y, b.x, -b.y);
	}
}

/* Familles de trajectoires optimales dans le repere de la voiture :
   bleu clair = ligne droite puis virage, jaune = capture en virage,
   vert = eloignement, rose = eloignement avec contournement, rouge = barriere,
   violet = commutation et ligne equivoque, blanc = cible */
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
		traj_direct (&tr, 1, s, 2*pi);
		draw_optimal (&tr, barrier.n, 9);
	}
	for (i=1; i<8; i++)
	{
		s = phib*i/8;
		traj_direct (&tr, 1, -s, v2*(2*pi-2*s) < l ? 2*pi-2*s : l/v2);
		draw_optimal (&tr, barrier.n, 14);
	}
	if (swerve)
		for (s=0.125; s<smax; s+=0.25)
		{
			traj_swerve (&tr, 1, s, 2*pi, 1);
			draw_optimal (&tr, nb, 10);
		}
	for (i=0; i<16; i++)
		if (hugs[i/8].ok)
		{
			traj_hug (&tr, &hugs[i/8], 1, hugs[i/8].hmax*(i%8)/8, 2*pi, 1);
			draw_optimal (&tr, i < 8 ? nb : barrier.n, 12);
		}
	for (i=1; i<barrier.n; i++)
	{
		/* la barriere peut commencer a l'interieur de la cible */
		if (barrier.e[i].x*barrier.e[i].x+barrier.e[i].y*barrier.e[i].y < l*l-1e-7) continue;
		setcolor (i < nb ? 4 : 5);
		segment (barrier.e[i-1].x, barrier.e[i-1].y, barrier.e[i].x, barrier.e[i].y);
		segment (barrier.e[i-1].x, -barrier.e[i-1].y, barrier.e[i].x, -barrier.e[i].y);
	}
	setcolor (15);
	circle (graphx(0), graphy(0), (int)(SIZE*l/vsize));
	line (graphx(0), graphy(0), graphx(0)+15, graphy(0));
}

/* ------------------------------------------------------------------ */
/* Resolution                                                          */

double ecart (Traj *tr, int kind, int side, double s, double t, double x0, double y0,
	      double *ex, double *ey)
{
	if (kind >= HUG) traj_hug (tr, &hugs[kind-HUG], side, s, t, 0);
	else if (kind == SWERVE) traj_swerve (tr, side, s, t, 0);
	else traj_direct (tr, side, s, t);
	*ex = tr->e[tr->n-1].x-x0;
	*ey = tr->e[tr->n-1].y-y0;
	return sqrt (*ex**ex+*ey**ey);
}

int valid (int kind, double s, double t)
{
	if (kind >= HUG) return s >= 0 && s <= hugs[kind-HUG].hmax && t >= 0 && t <= 2*pi;
	if (kind == SWERVE) return s >= 0 && s <= smax && t >= 0 && t <= 2*pi;
	/* au dela de t = l/v2 les captures en virage ne sont plus optimales */
	if (s < 0 && v2*t > l) return 0;
	return s > -phib && s < 60/(v1-v2) && t >= 0 && t <= 2*pi+(s<0 ? 2*s : 0);
}

/* Methode de Newton amortie : cherche s et t pour que la trajectoire parte de
   (x0,y0). Si show, affiche les trajectoires successives (cap initial a).
   Entree ou un clic abrege cet affichage.
   Renvoie le nombre de trajectoires calculees, ou 0 en cas d'echec. */
int newton (Traj *tr, int kind, int side, double x0, double y0, double *ps, double *pt,
	    int show, double a)
{
double s = *ps, t = *pt, e, ex, ey, e1, ax, ay, bx, by, d, ds, dtt, k, tn = 0, h = 1e-5;
int it, skip = 0;
	if (!valid (kind, s, t)) return 0;
	for (it=0; it<50; it++)
	{
		e = ecart (tr, kind, side, s, t, x0, y0, &ex, &ey);
		if (show)
		{
			traj (tr, kind, side, s, t);
			printf ("iteration %d : ", it);
			if (kind >= HUG) printf ("contour=%.5f", s);
			else if (kind == SWERVE) printf ("ligne=%.5f", s);
			else if (s >= 0) printf ("droite=%.5f", s);
			else printf ("phi=%.5f", -s);
			printf (" virage=%.5f temps=%.5f ecart=%.2e\n",
				t, tr->t[tr->n-1], e);
			fflush (stdout);
			if (graph && !skip)
			{
				cleardevice ();
				draw_target (x0, y0, a);
				draw_plane (tr, a);
				skip = wait_delay (0.7);
			}
		}
		if (e < 1e-8)
		{
			*ps = s;
			*pt = t;
			return it+1;
		}
		/* matrice jacobienne par differences finies */
		ds = s < 0 && s > -2*h ? -h : h;
		if (kind == SWERVE && s > smax-2*h) ds = -h;
		if (kind >= HUG && s > hugs[kind-HUG].hmax-2*h) ds = -h;
		ecart (tr, kind, side, s+ds, t, x0, y0, &ax, &ay);
		ax = (ax-ex)/ds;
		ay = (ay-ey)/ds;
		dtt = t > h ? -h : h;
		ecart (tr, kind, side, s, t+dtt, x0, y0, &bx, &by);
		bx = (bx-ex)/dtt;
		by = (by-ey)/dtt;
		d = ax*by-ay*bx;
		if (fabs (d) < 1e-12) return 0;
		ds = -(ex*by-ey*bx)/d;
		dtt = -(ax*ey-ay*ex)/d;
		/* on reduit le pas tant que l'ecart ne diminue pas */
		for (k=1; k>1e-4; k/=2)
		{
			tn = fmax (t+k*dtt, 0);
			if (!valid (kind, s+k*ds, tn)) continue;
			e1 = ecart (tr, kind, side, s+k*ds, tn, x0, y0, &ax, &ay);
			if (e1 < e) break;
		}
		if (k <= 1e-4) return 0;
		s += k*ds;
		t = tn;
	}
	return 0;
}

/* Cherche la trajectoire optimale partant de (x0,y0), avec plusieurs points
   de depart. Les equations peuvent avoir plusieurs solutions : on retient la
   plus rapide parmi celles que status() accepte ; a defaut, la poursuite
   directe ou le pieton fuit vraiment devant la voiture, et non vers elle.
   Renvoie le temps de capture, ou -1 si rien n'est trouve. *pkind, *pside,
   *ps, *pt : solution ; *ps0, *pt0 : point de depart qui y conduit en le moins
   d'iterations. */
double solve (Traj *tr, double x0, double y0, int *pkind, int *pside,
	      double *ps, double *pt, double *ps0, double *pt0)
{
double s, t, s0, t0, d, best = -1, T;
int kind, side, i, j, rank, bestrank = 3, it, bestit = 0;
	d = sqrt (x0*x0+y0*y0);
	side = y0 >= 0 ? 1 : -1;
	for (kind=DIRECT; kind<=HUG+1; kind++)
	for (i=0; i<6 && (kind < HUG ? kind == DIRECT || swerve : hugs[kind-HUG].ok); i++)
	for (j=0; j<9; j++)
	{
		if (kind >= HUG) s0 = hugs[kind-HUG].hmax*(i+0.02)/6;
		else if (kind == SWERVE) s0 = smax*(i+0.5)/6;
		else if (i < 4) s0 = (0.2+0.4*i)*d/(v1-v2);
		else s0 = -phib*(i-3)/3;
		t0 = kind >= HUG ? 0.02+j*j*0.03 : kind == SWERVE ? 0.1+j*0.5 : 0.3+j*0.8;
		if (j == 8) t0 = 0.01;
		s = s0;
		t = t0;
		it = newton (tr, kind, side, x0, y0, &s, &t, 0, 0);
		if (it == 0) continue;
		T = tr->t[tr->n-1];
		rank = status (tr, kind, side);
		if (rank == BEYOND && (kind != DIRECT || s < 0 || l+(v1-v2)*s-v2*t <= 0))
			rank = OTHER;
		if (rank == bestrank && kind == *pkind && it < bestit &&
		    fabs (s-*ps) < 1e-5 && fabs (t-*pt) < 1e-5)
		{
			/* meme solution, atteinte plus vite */
			bestit = it;
			*ps0 = s0;
			*pt0 = t0;
			continue;
		}
		if (rank > bestrank || (rank == bestrank && T >= best-1e-6)) continue;
		best = T;
		bestrank = rank;
		bestit = it;
		*pkind = kind;
		*pside = side;
		*ps = s;
		*pt = t;
		*ps0 = s0;
		*pt0 = t0;
	}
	return best;
}

/* ------------------------------------------------------------------ */

/* Verifications : accord avec la formule geometrique pour la poursuite
   directe, H = 0 et commande conforme aux adjoints sur toute la trajectoire,
   solution trouvee partout si les barrieres ne se coupent pas */
void tests ()
{
static Traj tr;
double x, y, c, e, h, r, s, t, s0, t0, s1, t1, em = 0, hm = 0;
int i, k, kind, side, st, n = 0, ns = 0, nh = 0, nc = 0, bad = 0;
	/* une grille de 17 x 17 positions, puis 2 cercles de 24 autour de la cible */
	for (k=0; k<17*17+48; k++)
	{
		if (k < 17*17)
		{
			x = -5+0.625*(k%17);
			y = -5+0.625*(k/17);
		}
		else
		{
			r = l+(k%2 ? 0.01 : 0.1);
			x = r*cos((k-17*17)/2*pi/12+0.01);
			y = r*sin((k-17*17)/2*pi/12+0.01);
		}
		if (x*x+y*y <= l*l) continue;
		c = solve (&tr, x, y, &kind, &side, &s, &t, &s0, &t0);
		n++;
		if (c >= 0)
		{
			traj (&tr, kind, side, s, t);
			st = status (&tr, kind, side);
		}
		else st = OTHER;
		if (st == OPTIMAL && doubtful (&tr)) st = OTHER;
		if (st != OPTIMAL) nc++;
		if (st != OPTIMAL) continue;
		e = tangent (x, fabs (y), &s1, &t1);
		if (kind >= HUG) nh++;
		if (kind == SWERVE || kind == HUG)
		{
			ns++;
			/* la poursuite directe serait plus rapide, mais le pieton
			   peut l'eviter */
			if (e >= 0 && c < e-1e-6)
			{
				printf ("(%g,%g) : eloignement %.5f < direct %.5f\n", x, y, c, e);
				bad++;
			}
		}
		else if (kind == DIRECT && s >= 0)
		{
			em = fmax (em, fabs (c-e));
			if (fabs (c-e) > 1e-6)
			{
				printf ("(%g,%g) : calcul %.5f, formule %.5f\n", x, y, c, e);
				bad++;
			}
		}
		for (i=1; i<tr.n; i++)
		{
			r = sqrt (tr.e[i].p*tr.e[i].p+tr.e[i].q*tr.e[i].q);
			h = fabs (hamiltonian (tr.e[i], tr.u[i]))/r;
			hm = fmax (hm, h);
			if (tr.u[i]*(tr.e[i].q*tr.e[i].x-tr.e[i].p*tr.e[i].y)/r < -1e-4)
			{
				printf ("(%g,%g) : commande incoherente\n", x, y);
				bad++;
				break;
			}
		}
	}
	if ((swerve || nozone) && nc > n/20) bad++;
	if (hm > 1e-4) bad++;
	printf ("Verifications : %d positions dont %d avec eloignement"
		" (%d avec contournement),\n"
		"ecart maximal avec la formule directe %.1e, |H| maximal %.1e\n",
		n, ns, nh, em, hm);
	printf ("Positions sans solution optimale : %d%s\n", nc,
		xcross > 0 ? " (le pieton s'echappe)" :
		nozone ? " (eloignement jamais necessaire)" :
		!swerve ? " (eloignement non calcule pour ces parametres)" :
		"");
	e = sqrt (1-v2*v2)+v2*asin (v2)-1;
	if ((xcross > 0) != (l < e)) bad++;
	printf ("Critere d'Isaacs : l=%g, seuil=%.4f ; les barrieres %s\n", l, e,
		xcross > 0 ? "se coupent" : "ne se coupent pas");
	printf ("%s\n", bad ? "ECHEC" : "OK");
	if (bad) exit (2);
}

/* ------------------------------------------------------------------ */
/* Partie contre l'ordinateur (option -j)                              */

int human = 0;			/* 'v' : le joueur conduit la voiture, 'p' : il est le pieton */

#define NOCAPTURE 1000.		/* le pieton peut s'echapper */
#define PRUDENCE 0.01		/* rayon ajoute a l pour le pieton de l'ordinateur */
#define NEAR 0.05		/* distance a la barriere ou il la longe */
#define HSTEP 0.02		/* duree d'un pas de game.c */

/* Solution pour la position courante */
struct
{
	int known;		/* 0 avant le premier calcul */
	double x, y;
	int ok;			/* 0 : pas de capture */
	int kind, side;
	double s, t, T;
	double u, psi;		/* commandes optimales */
} cur;

/* Essaie la trajectoire (kind,s,t) ; la retient si elle est optimale et plus
   rapide que cur */
void try_solution (Traj *tr, int kind, int side, double s, double t)
{
double T;
	traj (tr, kind, side, s, t);
	T = tr->t[tr->n-1];
	if ((cur.ok && T >= cur.T) || status (tr, kind, side) != OPTIMAL) return;
	cur.ok = 1;
	cur.kind = kind;
	cur.side = side;
	cur.s = s;
	cur.t = t;
	cur.T = T;
	cur.psi = atan2 (tr->e[tr->n-1].q, tr->e[tr->n-1].p);
	/* fin de virage plus courte qu'un pas : on braque moins */
	t = fmin (1, t/HSTEP);
	if (kind == DIRECT) cur.u = side*(s > 0 ? t : 1);
	else if (kind == SWERVE) cur.u = -side*(s > sline ? t : 1);
	else cur.u = hugs[kind-HUG].u*side;
}

/* Calcule cur pour le pieton en (x,y). Le calcul complet est trop long pour
   etre refait a chaque pas : on part de la formule geometrique et de la
   solution precedente, et on n'y recourt que si elles ne conviennent plus. */
void locate (double x, double y)
{
static Traj tr;
double s, t, s0, t0;
int kind, side = y >= 0 ? 1 : -1, was = cur.known && cur.ok;
State a, b;
	if (cur.known && x == cur.x && y == cur.y) return;
	a.x = cur.x;
	a.y = fabs (cur.y);
	b.x = x;
	b.y = fabs (y);
	cur.x = x;
	cur.y = y;
	cur.ok = 0;
	/* hors des barrieres, on y reste tant qu'on ne les franchit pas */
	if (cur.known && !was && xcross > 0 && !crosses_barrier (a, b, nb)) return;
	if (x*x+y*y <= l*l)
	{
		cur.known = 0;
		cur.T = 0;
		return;
	}
	cur.known = 1;
	kind = cur.kind;
	s0 = cur.s;
	t0 = cur.t;
	if (tangent (x, fabs (y), &s, &t) >= 0) try_solution (&tr, DIRECT, side, s, t);
	if (was && newton (&tr, kind, side, x, y, &s0, &t0, 0, 0))
		try_solution (&tr, kind, side, s0, t0);
	if (!cur.ok && solve (&tr, x, y, &kind, &side, &s, &t, &s0, &t0) >= 0)
		try_solution (&tr, kind, side, s, t);
}

double game_value (double x, double y)
{
	if (x*x+y*y <= l*l) return 0;
	locate (x, y);
	return cur.ok ? cur.T : NOCAPTURE;
}

double game_car (double x, double y)
{
double d;
	locate (x, y);
	if (cur.ok) return cur.u;
	d = 10*atan2 (y, x);		/* droit vers le pieton */
	return d > 1 ? 1 : d < -1 ? -1 : d;
}

/* Les adjoints donnent la meilleure direction si la voiture joue bien. Si elle
   braque au contraire vers le pieton alors qu'il est juste derriere la barriere,
   il doit d'abord ne pas la franchir : il prend la direction (p,q) de celle-ci,
   la seule qui l'en empeche quand la voiture braque a fond. */
double game_ped (double x, double y, double u)
{
int i, k = 0, side = y >= 0 ? 1 : -1;
double d, dm = 1e30;
	locate (x, y);
	if (x*x+y*y <= l*l) return atan2 (y, x);
	if (cur.ok && (cur.kind == DIRECT || cur.kind == HUG+1 || u*side < -0.5)) return cur.psi;
	for (i=0; i<nb; i++)
	{
		d = hypot (barrier.e[i].x-x, barrier.e[i].y-side*y);
		if (d >= dm) continue;
		dm = d;
		k = i;
	}
	if (dm < NEAR && !nozone) return atan2 (side*barrier.e[k].q, barrier.e[k].p);
	return cur.ok ? cur.psi : atan2 (y, x);
}

/* Esquive : trajectoires quand le pieton peut s'echapper. Il n'y a pas de
   capture d'ou remonter le temps : on simule les deux joueurs pas a pas, comme
   dans le jeu, pendant TDODGE. (x,y) = position du pieton dans le plan. */
#define TDODGE 30.

void dodge (double x, double y, double a)
{
Game g = { 0, v1, v2, 1, l, speed, game_value, NOCAPTURE, game_car, game_ped };
Position p;
double l0 = l, prudence, xr, yr, u, d, dmin = 1e30, tmin = 0, x0, x1, y0, y1;
int i, n = (int)(TDODGE/HSTEP+0.5), end = 1, k = 0;
	/* marge plus faible si le depart est tout pres d'une barriere */
	for (prudence=PRUDENCE; end && prudence>1e-4; prudence/=3)
	{
		l = l0+prudence;
		compute_barrier ();
		cur.known = 0;
		p.t = p.x1 = p.y1 = 0;
		p.a = a;
		p.x2 = x;
		p.y2 = y;
		path.n = 0;
		add_path (0, 0, 0, a, x, y);
		dmin = 1e30;
		for (i=0, end=0; i<n && !end; i++)
		{
			xr = p.x2-p.x1;
			yr = p.y2-p.y1;
			rotation (-p.a, &xr, &yr);
			u = game_car (xr, yr);
			end = game_move (&g, &p, u, p.a+game_ped (xr, yr, u), v2, HSTEP);
			add_path (p.t, p.x1, p.y1, p.a, p.x2, p.y2);
			d = hypot (p.x2-p.x1, p.y2-p.y1);
			if (d >= dmin) continue;
			dmin = d;
			tmin = p.t;
			k = path.n-1;
		}
	}
	l = l0;
	compute_barrier ();
	printf ("Le pieton est hors des barrieres : il peut s'echapper.\n");
	if (end)
	{
		printf ("Il est trop pres de l'une d'elles pour simuler l'esquive.\n");
		return;
	}
	printf ("Esquive simulee pendant %g : la voiture s'approche au plus a %.3f\n"
		"(a t = %.2f), sans capture puisque l = %g\n", TDODGE, dmin, tmin, l);
	if (!graph) return;
	x0 = x1 = px1[0];
	y0 = y1 = py1[0];
	for (i=0; i<path.n; i++)
	{
		x0 = fmin (x0, fmin (px1[i], px2[i]));
		x1 = fmax (x1, fmax (px1[i], px2[i]));
		y0 = fmin (y0, fmin (py1[i], py2[i]));
		y1 = fmax (y1, fmax (py1[i], py2[i]));
	}
	vsize = fmax (x1-x0, y1-y0)+1;
	vx = (x0+x1-vsize)/2;
	vy = (y0+y1-vsize)/2;
	cleardevice ();
	setcolor (12);
	circle (graphx(px1[0]), graphy(py1[0]), 5);
	for (i=1; i<path.n; i++) segment (px1[i-1], py1[i-1], px1[i], py1[i]);
	/* cercle de capture a la fin, et au moment ou la voiture est au plus pres */
	n = path.n-1;
	circle (graphx(px1[n]), graphy(py1[n]), (int)(SIZE*l/vsize));
	circle (graphx(px1[k]), graphy(py1[k]), (int)(SIZE*l/vsize));
	setcolor (10);
	circle (graphx(px2[k]), graphy(py2[k]), 2);
	circle (graphx(px2[0]), graphy(py2[0]), 5);
	for (i=1; i<path.n; i++) segment (px2[i-1], py2[i-1], px2[i], py2[i]);
	pause_input ("Voiture en rose, pieton en vert. Entree ou clic : suite");
	animation (&path, TDODGE, speed, vx, vy, vsize, l);
}

void chauffeur (double x, double y, double a)
{
static Traj tr;
double xr, yr, T, s, t, s0, t0, s1, t1, x1;
int kind, side, st;
	/* position relative dans le repere de la voiture */
	xr = x;
	yr = y;
	rotation (-a, &xr, &yr);

	if (fabs (x) < 1e-12) x = 0;	/* arrondis de la rotation */
	if (fabs (y) < 1e-12) y = 0;
	printf ("\nPieton en (%g,%g), cap de la voiture %g degres\n", x, y, a*180/pi);
	if (x*x+y*y <= l*l)
	{
		printf ("Capture immediate\n");
		return;
	}
	if (nozone) printf ("L'eloignement n'est jamais necessaire : la poursuite directe est toujours optimale\n");
	else if (xcross < 0 && !swerve)
		printf ("La manoeuvre d'eloignement n'a pas pu etre calculee pour ces parametres\n");
	T = solve (&tr, xr, yr, &kind, &side, &s, &t, &s0, &t0);
	if (xcross > 0)
	{
		if (T >= 0) traj (&tr, kind, side, s, t);
		if (T < 0 || status (&tr, kind, side) != OPTIMAL)
		{
			dodge (x, y, a);
			return;
		}
	}
	if (T < 0)
	{
		if (swerve || nozone) printf ("Aucune solution trouvee pour cette position. Voir chauffeur_isaacs.\n");
		else printf ("La voiture doit d'abord s'eloigner. Voir chauffeur_isaacs.\n");
		return;
	}
	vsize = 2*(sqrt (x*x+y*y)+v2*T+1);
	vx = -vsize/2;
	vy = -vsize/2;
	if (graph) printf ("Trajectoires successives ; croix blanche = position demandee.\n"
		"Entree ou clic : passer a la derniere\n");
	newton (&tr, kind, side, xr, yr, &s0, &t0, 1, a);
	traj (&tr, kind, side, s, t);

	printf ("\n");
	s1 = s;
	t1 = t;
	if (kind == HUG+1)
	{
		printf ("Le pieton longe le cercle de capture de %.3f a %.3f\n", t, t+s);
		s1 = hugs[1].s;
		t1 = t+s+hugs[1].t;
	}
	else if (kind != DIRECT)
	{
		printf ("Eloignement : virage a fond a %s pendant %.3f", side > 0 ? "droite" : "gauche",
			kind == HUG ? t+s+hugs[0].t : t);
		if (kind == HUG)
		{
			printf ("\n  (le pieton longe le cercle de capture de %.3f a %.3f)", t, t+s);
			s = hugs[0].s;
		}
		if (s > sline) printf (", puis ligne droite pendant %.3f", (s-sline)/(v1-v2));
		printf ("\n");
		edge_state (s, &s1, &t1, &x1);
		printf ("Poursuite : ");
		if (s > sline)
			printf ("(pieton juste derriere, la voiture peut aussi tourner de l'autre cote)\n  ");
	}
	printf ("virage a fond a %s pendant %.3f, puis ", side > 0 ? "gauche" : "droite", t1);
	if (s1 >= 0) printf ("ligne droite pendant %.3f\n", s1);
	else printf ("capture en virage (phi = %.1f degres)\n", -s1*180/pi);
	printf ("Adjoints initiaux : p=%.5f q=%.5f\n", tr.e[tr.n-1].p, tr.e[tr.n-1].q);
	st = status (&tr, kind, side);
	x1 = tangent (xr, fabs (yr), &s1, &t1);
	if (st == OPTIMAL)
	{
		printf ("Temps de capture : %.3f%s\n", T,
			doubtful (&tr) ? ", ou davantage (voir chauffeur_isaacs)" : "");
		if ((kind == SWERVE || kind == HUG) && x1 >= 0)
			printf ("(poursuite directe : %.3f, mais le pieton peut l'eviter)\n", x1);
	}
	else
	{
		printf ("ATTENTION : cette trajectoire n'est pas optimale.\n");
		printf ("Aucune solution trouvee pour cette position. Voir chauffeur_isaacs.\n");
	}
	if (graph)
	{
		cleardevice ();
		draw_plane (&tr, a);
		pause_input ("Voiture en rose, pieton en vert. Entree ou clic : suite");
		animation (&path, T, speed, vx, vy, vsize, l);
	}
}

/* Partie a partir de la position (x,y) du plan. Le pieton de l'ordinateur joue
   comme si l etait un peu plus grand : il ne frole ni la cible ni la barriere. */
void play_from (double x, double y, double a)
{
Game g = { human == 'v', v1, v2, 1, l, speed, game_value, NOCAPTURE, game_car, game_ped };
Position p = { 0, 0, 0, a, x, y };
	if (x*x+y*y <= l*l)
	{
		printf ("Capture immediate\n");
		return;
	}
	if (human == 'v')
	{
		l += PRUDENCE;
		compute_barrier ();
	}
	cur.known = 0;
	play_game (&g, p);
	if (human == 'v')
	{
		l = g.l;
		compute_barrier ();
	}
}

/* ------------------------------------------------------------------ */

/* Montre les trajectoires optimales dans le repere de la voiture, sur
   lesquelles on choisit a la souris autant de positions qu'on veut */
void explore (double x, double y, double a)
{
double xr = x, yr = y;
int first;
	rotation (-a, &xr, &yr);
	for (first=1; ; first=0)
	{
		draw_field ();
		printf ("\nTrajectoires optimales dans le repere de la voiture\n");
		if (!choose_position (first, vx, vy, vsize, 1e9, &xr, &yr)) break;
		x = xr;
		y = yr;
		rotation (a, &x, &y);
		if (human) play_from (x, y, a);
		else chauffeur (x, y, a);
	}
}

void usage ()
{
	fprintf (stderr,
"chauffeur [-n] [-t] [-w v2] [-l l] [-x x] [-y y] [-a angle] [-v vitesse] [-j v|p]\n"
"  -n  sans affichage graphique\n"
"  -t  verifications\n"
"  -w  vitesse du pieton (0 <= v2 < 1, celle de la voiture est 1)\n"
"  -l  rayon de capture (le rayon de braquage est 1)\n"
"  -x -y  position initiale du pieton, la voiture etant en (0,0) ;\n"
"      on peut ensuite en choisir d'autres a la souris\n"
"  -a  cap initial de la voiture en degres (0 = axe des x)\n"
"  -v  vitesse de l'animation finale (1 = temps reel, une unite de temps par\n"
"      seconde ; 2 = deux fois plus vite ; 0 = pas d'animation)\n"
"  -j  jouer contre l'ordinateur, a la souris : v = conduire la voiture,\n"
"      p = etre le pieton ; -v regle alors la vitesse de la partie\n");
	exit (1);
}

int main (int argc, char **argv)
{
int c, test = 0, driver = HERCMONO, mode = HERCMONOHI;
double x = -3, y = 1, a = 0;
	while ((c = getopt (argc, argv, "ntw:l:x:y:a:v:j:")) != -1)
		switch (c)
		{
			case 'n': graph = 0; break;
			case 't': test = 1; break;
			case 'w': v2 = atof (optarg); break;
			case 'l': l = atof (optarg); break;
			case 'x': x = atof (optarg); break;
			case 'y': y = atof (optarg); break;
			case 'a': a = atof (optarg)*pi/180; break;
			case 'v': speed = atof (optarg); break;
			case 'j': human = optarg[0]; if (human != 'v' && human != 'p') usage (); break;
			default: usage ();
		}
	if (v2 < 0 || v2 >= v1 || l <= 0 || speed < 0) usage ();
	printf ("Chauffeur homicide : v1=%g v2=%g l=%g\n", v1, v2, l);
	compute_barrier ();
	if (test) tests ();
	if (graph && getenv ("DISPLAY") == NULL)
	{
		printf ("DISPLAY non defini : pas d'affichage graphique\n");
		graph = 0;
	}
	if (human && (!graph || speed == 0))
	{
		fprintf (stderr, "-j ne s'utilise pas avec -n ou -v 0, ni sans affichage\n");
		exit (1);
	}
	if (graph) initgraph (&driver, &mode, "");
	if (xcross > 0)
		printf ("Les barrieres se coupent : le pieton peut s'echapper "
			"s'il n'est pas entre elles\n");
	if (graph) explore (x, y, a);
	else chauffeur (x, y, a);
	if (graph) restorecrtmode ();
	return 0;
}
