/*
 * Jeu du chauffeur homicide : resolution en boucle fermee de l'equation
 * de Hamilton - Jacobi - Bellman - Isaacs sur une grille.
 *
 * build : cc -O2 -o chauffeur_isaacs chauffeur_isaacs.c game.c animation.c input.c graphics.c -lX11 -lm
 *
 * Deux jeux sont traites :
 *
 *  - par defaut, le chauffeur homicide d'Isaacs : braquage borne
 *    (rayon R = 1), vitesse v1 = 1, capture a la distance l.
 *    Valeur V(x,y) = temps de capture, solution de
 *        min_u max_psi ( 1 + grad V . f ) = 0,   V = 0 si r <= l
 *
 *  - option -p, le jeu de poursuite de chauffeur.c : duree fixe T,
 *    critere  integrale de ( u^2 + x^2 + y^2 ) dt, minimise par le chauffeur
 *    et maximise par le pieton. (Dans chauffeur.c le critere du pieton ne
 *    contient pas u^2, mais ce terme ne depend pas de lui : ses choix
 *    optimaux sont les memes et le jeu est a somme nulle.)
 *
 * L'etat est la position (x,y) du pieton dans le repere de la voiture :
 * x vers l'avant, y vers la gauche ; u > 0 = virage a gauche.
 * (Notations de optim.pdf : x1 = -y, x2 = x, u1 = -u.)
 *
 * Schema semi-lagrangien : pendant un pas dt la voiture suit un arc de cercle,
 * le pieton une ligne droite, et
 *        V(P) = min_u max_psi [ cout(dt) + V(P') ]
 * avec interpolation bilineaire de V en P'.
 *
 * Limite : V est discontinue sur la "barriere" d'Isaacs, au dela de laquelle
 * la voiture doit d'abord s'eloigner avant de revenir. L'interpolation lisse
 * cette discontinuite : pres d'elle, la trajectoire simulee peut s'ecarter de
 * V (un avertissement est affiche). Quand l/R est proche du seuil d'evasion,
 * V elle-meme est imprecise. Affiner alors la grille (-g).
 * Au dela de la barriere, V est surestimee (d'environ 0.5 pour la grille par
 * defaut) et l'erreur ne decroit que comme la racine carree du pas de la
 * grille : chauffeur.c, qui calcule cette manoeuvre, y est plus precis.
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <unistd.h>
#include "graphics.h"
#include "animation.h"
#include "input.h"
#include "game.h"

void cleardevice (void);
int setcolor (int c);
void fillrectangle (int x1, int y1, int x2, int y2);
void line (int x1, int y1, int x2, int y2);
void circle (int x, int y, int radius);

#define PI 3.14159265358979323846
#define NPSI 36			/* directions possibles du pieton */
#define NUMAX 41		/* nombre maximal de commandes de la voiture */
#define TMAX 100.0		/* au dela : pas de capture */
#define MAXSWEEP 2000
#define TOL 1e-5
#define MAXSTEP 20000

/* Parametres du jeu */
int poursuite = 0;
double v1 = 1, v2 = 0.3;
double k = 1;			/* vitesse angulaire = k * u (v1/R ou v1/L) */
double l = 0.5;			/* rayon de capture */
double T = 3;			/* duree du jeu de poursuite */

/* Grille : n x n points sur [-X,X] x [-X,X] */
int n = 241;
double X = 6, dx, dt;
int nlayers;			/* nombre de pas de temps (poursuite) */
int every = 0;			/* option -b : une carte tous les every balayages */
int every_traj = 0;		/* option -s : une trajectoire tous les every_traj */
double startx, starty, starta;	/* position initiale relative, cap de la voiture */
int graph = 1;
double *V;			/* V[couche*n*n + j*n + i], couche = pas restants */

/* Commandes et transitions precalculees : P' = rotation(-phi) P + b */
int nu;
double U[NUMAX], cphi[NUMAX], sphi[NUMAX];
double bx[NUMAX][NPSI], by[NUMAX][NPSI];

void init_transitions ()
{
int iu, ip;
double phi, dax, day, zx, zy;
	for (iu=0; iu<nu; iu++)
	{
		phi = k*U[iu]*dt;
		cphi[iu] = cos(phi);
		sphi[iu] = sin(phi);
		dax = v1*dt;
		day = 0;
		if (fabs(phi) > 1e-9)
		{
			dax = v1*dt*sin(phi)/phi;
			day = v1*dt*(1-cos(phi))/phi;
		}
		for (ip=0; ip<NPSI; ip++)
		{
			zx = v2*dt*cos(2*PI*ip/NPSI) - dax;
			zy = v2*dt*sin(2*PI*ip/NPSI) - day;
			bx[iu][ip] = cphi[iu]*zx + sphi[iu]*zy;
			by[iu][ip] = -sphi[iu]*zx + cphi[iu]*zy;
		}
	}
}

/* Valeur en un point quelconque, avec m pas restants (m=0 pour l'homicide) */
double value (int m, double x, double y)
{
double xc, yc, fx, fy, v, *w;
int i, j;
	xc = x < -X ? -X : x > X ? X : x;
	yc = y < -X ? -X : y > X ? X : y;
	fx = (xc+X)/dx;
	fy = (yc+X)/dx;
	i = (int)fx; if (i > n-2) i = n-2;
	j = (int)fy; if (j > n-2) j = n-2;
	fx -= i;
	fy -= j;
	w = V + (size_t)m*n*n + (size_t)j*n + i;
	v = (1-fy)*((1-fx)*w[0]+fx*w[1]) + fy*((1-fx)*w[n]+fx*w[n+1]);
	if (xc != x || yc != y)		/* prolongement hors de la grille */
	{
		if (poursuite)
			v += m*dt*(x*x+y*y-xc*xc-yc*yc);
		else
			v += sqrt((x-xc)*(x-xc)+(y-yc)*(y-yc))/(v1-v2);
	}
	if (!poursuite && v > TMAX) v = TMAX;
	return v;
}

void move (double x, double y, int iu, int ip, double *px, double *py)
{
	*px = cphi[iu]*x + sphi[iu]*y + bx[iu][ip];
	*py = -sphi[iu]*x + cphi[iu]*y + by[iu][ip];
}

/* Cout d'un pas de P0 vers P1 ; *fini = 1 s'il y a capture */
double stepcost (double x0, double y0, double x1, double y1, int iu, int *fini)
{
double r0, r1;
	*fini = 0;
	if (poursuite)
		return dt*(U[iu]*U[iu] + 0.5*(x0*x0+y0*y0+x1*x1+y1*y1));
	if (x1*x1+y1*y1 > l*l) return dt;
	*fini = 1;
	r0 = sqrt(x0*x0+y0*y0);
	r1 = sqrt(x1*x1+y1*y1);
	if (r0 <= l) return 0;
	return dt*(r0-l)/(r0-r1);
}

/* Meilleure reponse du pieton a la commande iu, m pas restant apres ce pas.
   Abandonne des que la valeur atteint stop (inutile pour le min). */
double best_ped (int m, double x, double y, int iu, double stop, int *pip)
{
double best = -1e30, v, x1, y1;
int ip, fini;
	for (ip=0; ip<NPSI; ip++)
	{
		move (x, y, iu, ip, &x1, &y1);
		v = stepcost (x, y, x1, y1, iu, &fini);
		if (!fini) v += value (m, x1, y1);
		if (v > best)
		{
			best = v;
			*pip = ip;
			if (best >= stop) break;
		}
	}
	return best;
}

/* min_u max_psi */
double minmax (int m, double x, double y, int *piu, int *pip)
{
double best = 1e30, v;
int iu, ip;
	*piu = 0;
	*pip = 0;
	for (iu=0; iu<nu; iu++)
	{
		v = best_ped (m, x, y, iu, best, &ip);
		if (v < best)
		{
			best = v;
			*piu = iu;
			*pip = ip;
		}
	}
	return best;
}

void setup ()
{
int iu;
double umax;
	dx = 2*X/(n-1);
	if (poursuite)
	{
		nu = NUMAX;
		umax = 4;
		nlayers = (int)(T/0.05+0.5);
		dt = T/nlayers;
	}
	else
	{
		/* L'hamiltonien est lineaire en u : virage a fond ou tout droit */
		nu = 3;
		umax = 1;
		nlayers = 0;
		dt = 1.5*dx;
		if (dt > 0.5*l/(v1+v2)) dt = 0.5*l/(v1+v2);
	}
	for (iu=0; iu<nu; iu++) U[iu] = umax*(2.0*iu/(nu-1)-1);
	init_transitions ();
	V = calloc ((size_t)(nlayers+1)*n*n, sizeof(double));
	if (V == NULL)
	{
		fprintf (stderr, "Memoire insuffisante\n");
		exit (1);
	}
}

void show_progress (int s, int m);
void show_traj (int s, int m);

void solve_poursuite ()
{
int m, i, j, iu, ip;
	for (m=1; m<=nlayers; m++)
	for (j=0; j<n; j++)
	for (i=0; i<n; i++)
		V[(size_t)m*n*n+j*n+i] = minmax (m-1, -X+i*dx, -X+j*dx, &iu, &ip);
}

/* Iteration sur les valeurs (Gauss-Seidel, 4 sens de balayage) */
int solve_homicide ()
{
int s, i, j, a, b, iu, ip;
double x, y, r, v, d, delta;
	for (j=0; j<n; j++)
	for (i=0; i<n; i++)
	{
		x = -X+i*dx;
		y = -X+j*dx;
		r = sqrt(x*x+y*y);
		/* Dans la cible : prolongement negatif, pour placer
		   le bord r = l avec precision entre deux points */
		V[j*n+i] = r <= l ? (r-l)/(v1-v2) : TMAX;
	}
	if (every > 0) show_progress (0, 0);
	if (every_traj > 0) show_traj (0, 0);
	for (s=1; s<=MAXSWEEP; s++)
	{
		delta = 0;
		for (b=0; b<n; b++)
		for (a=0; a<n; a++)
		{
			i = (s&1) ? a : n-1-a;
			j = (s&2) ? b : n-1-b;
			x = -X+i*dx;
			y = -X+j*dx;
			if (x*x+y*y <= l*l) continue;
			v = minmax (0, x, y, &iu, &ip);
			if (v > TMAX) v = TMAX;
			d = V[j*n+i] - v;
			if (d > 0)
			{
				V[j*n+i] = v;
				if (d > delta) delta = d;
			}
		}
		if (every > 0 && (s % every == 0 || delta < TOL)) show_progress (s, 0);
		if (every_traj > 0 && (s % every_traj == 0 || delta < TOL)) show_traj (s, 0);
		if (delta < TOL) return s;
	}
	return -1;
}

/* ------------------------------------------------------------------ */
/* Simulation                                                          */

/* Strategies : 0 = optimale ; sinon strategies de test.
   Voiture : 1 = braque a fond vers le pieton, 2 = hasard, 3 = tout droit.
   Pieton  : 1 = hasard, 2 = fuit droit devant la voiture,
             >= 100 : cap fixe de (sp-100)*15 degres dans le plan. */

double trt[MAXSTEP+1], tra[MAXSTEP+1];	/* instants, caps de la voiture */
double trx1[MAXSTEP+1], try1[MAXSTEP+1], trx2[MAXSTEP+1], try2[MAXSTEP+1];
int trn;
int closest = -1;	/* esquive : point ou la voiture est au plus pres, sinon -1 */
Path path = { 0, trt, trx1, try1, tra, trx2, try2 };

/* (x,y) : pieton dans le repere de la voiture, de cap initial a ;
   layers : duree du jeu en pas de temps (poursuite) */
double simulate_from (int layers, double x, double y, double a,
		      int sc, int sp, double *pcu)
{
double cost = 0, cu = 0, c, xn, yn, xc = 0, yc = 0;
int step, m, iu, ip, fini, last;
	last = poursuite ? layers : MAXSTEP;
	if (!poursuite && last > TMAX/dt) last = (int)(TMAX/dt);
	for (step=0; ; step++)
	{
		trt[step] = step*dt;
		tra[step] = a;
		trx1[step] = xc;
		try1[step] = yc;
		trx2[step] = xc + x*cos(a) - y*sin(a);
		try2[step] = yc + x*sin(a) + y*cos(a);
		trn = step+1;
		if (step >= last) break;
		if (!poursuite && x*x+y*y <= l*l) break;
		m = poursuite ? layers-1-step : 0;

		minmax (m, x, y, &iu, &ip);
		if (sc == 1) iu = y > 0 ? nu-1 : 0;
		if (sc == 2) iu = rand() % nu;
		if (sc == 3) iu = (nu-1)/2;
		/* le pieton repond a la commande effectivement jouee */
		if (sc != 0) best_ped (m, x, y, iu, 1e30, &ip);
		if (sp == 1) ip = rand() % NPSI;
		if (sp == 2) ip = (int)floor(atan2(y,x)*NPSI/(2*PI)+0.5);
		if (sp >= 100) ip = (int)floor(((sp-100)*PI/12-a)*NPSI/(2*PI)+0.5);
		ip = ((ip % NPSI) + NPSI) % NPSI;

		move (x, y, iu, ip, &xn, &yn);
		c = stepcost (x, y, xn, yn, iu, &fini);
		cost += c;
		cu += dt*U[iu]*U[iu];

		if (fabs(k*U[iu]) < 1e-9)
		{
			xc += v1*dt*cos(a);
			yc += v1*dt*sin(a);
		}
		else
		{
			xc += v1/(k*U[iu])*(sin(a+k*U[iu]*dt)-sin(a));
			yc -= v1/(k*U[iu])*(cos(a+k*U[iu]*dt)-cos(a));
		}
		a += k*U[iu]*dt;
		x = xn;
		y = yn;
	}
	if (!poursuite && x*x+y*y > l*l) cost = TMAX;
	if (pcu != NULL) *pcu = cu;
	return cost;
}

double simulate (double x, double y, double a, int sc, int sp, double *pcu)
{
	return simulate_from (nlayers, x, y, a, sc, sp, pcu);
}

/* ------------------------------------------------------------------ */
/* Verifications (option -t)                                           */

/* Poursuite directe (solution d'Isaacs hors de la barriere) : la voiture braque a fond
   puis va tout droit, le pieton fuit dans la direction de ce segment.
   V = (D-l)/(v1-v2), D = longueur du plus court chemin arc + tangente.
   Au dela de la barriere, V est plus grande (manoeuvre de degagement) :
   c'est donc une borne inferieure de V. Renvoie -1 si le pieton est dans un cercle de braquage ou si la capture
   aurait lieu avant la fin du virage. */
double exact (double x, double y)
{
double R = v1/k, d2, s, alpha, t;
	y = fabs(y);			/* virage a gauche, centre (0,R) */
	d2 = x*x+(y-R)*(y-R);
	if (d2 < R*R) return -1;
	s = sqrt(d2-R*R);
	/* angle du rayon centre->P, moins l'angle centre->point de tangence */
	alpha = atan2(y-R,x) - atan2(s,R) + PI/2;
	while (alpha < -1e-9) alpha += 2*PI;
	while (alpha >= 2*PI-1e-9) alpha -= 2*PI;
	t = (R*alpha+s-l)/(v1-v2);
	if (v1*t < R*alpha) return -1;
	return t;
}

void tests ()
{
double px[6] = { 3, 2, 0, -1, -3, 4 }, py[6] = { 0, 2, 3, 2.5, 1, -3 };
double v, e, c, lo, hi, tol;
int i, s, bad = 0;
	tol = 0.05;
	printf ("\nVerifications (tolerance %g %%)\n", 100*tol);
	printf ("optimal : les deux joueurs suivent la strategie calculee\n");
	printf ("pieton devie : le plus grand cout obtenu, doit etre <= V\n");
	printf ("voiture devie : le plus petit cout obtenu, doit etre >= V\n");
	if (!poursuite)
		printf ("direct : temps de la poursuite directe (exact), V doit etre >=\n");
	printf ("\n");
	printf ("    x     y         V%s   optimal  pieton devie  voiture devie\n",
		poursuite ? "" : "   direct");
	for (i=0; i<6; i++)
	{
		v = value (nlayers, px[i], py[i]);
		printf ("%5.1f %5.1f  %8.3f", px[i], py[i], v);
		if (!poursuite)
		{
			e = exact (px[i], py[i]);
			if (e < 0) printf ("        -");
			else printf (" %8.3f", e);
			if (e >= 0 && v < e*(1-tol)) bad++;
		}
		c = simulate (px[i], py[i], 0, 0, 0, NULL);
		if (fabs(c-v) > tol*v) bad++;
		hi = 0;
		for (s=0; s<26; s++)
			hi = fmax (hi, simulate (px[i], py[i], 0, 0, s<2 ? s+1 : 98+s, NULL));
		lo = 1e30;
		for (s=1; s<=3; s++)
			lo = fmin (lo, simulate (px[i], py[i], 0, s, 0, NULL));
		if (hi > v*(1+tol)) bad++;
		if (lo < v*(1-tol)) bad++;
		printf ("  %8.3f  %12.3f  %13.3f\n", c, hi, lo);
	}
	if (!poursuite)
	{
		c = k*l/v1;
		e = sqrt(1-v2*v2/v1/v1)+v2/v1*asin(v2/v1)-1;
		printf ("\nCritere d'Isaacs : l/R = %.4f, seuil = %.4f : %s\n", c, e,
			c > e ? "capture depuis toute position"
			      : "le pieton peut s'echapper");
		for (s=0, i=0; i<n*n; i++) if (V[i] > TMAX/2) s++;
		printf ("Grille : pas de capture pour %.1f %% des positions\n",
			100.0*s/n/n);
		if ((s > 0) != (c < e)) bad++;
	}
	printf ("%s\n", bad ? "ECHEC : resultats imprecis pour ces parametres, affiner la grille (-g)" : "OK");
	if (bad) exit (2);
}

/* ------------------------------------------------------------------ */
/* Affichage                                                           */

#define SIZE 600
#define MARGIN 50

/* Valeur maximale (hors "pas de capture") de la couche m */
double max_value (int m)
{
int i;
double v, vmax = 0;
	for (i=0; i<n*n; i++)
	{
		v = V[(size_t)m*n*n+i];
		if ((poursuite || v < TMAX/2) && v > vmax) vmax = v;
	}
	return vmax;
}

/* Carte de V (couche layer) dans le repere de la voiture : chaque bande de couleur
   correspond a 1/12 de vmax (au dela : derniere bande) ; gris fonce = pas de capture */
void draw_value (int layer, double vmax)
{
#define NCELL 120
static int col[NCELL][NCELL];
int i, j, i0, c, m = NCELL, q = SIZE/NCELL;
int bands[12] = { 1, 9, 3, 11, 2, 10, 14, 6, 12, 4, 5, 13 };
double x, y, v;
	if (vmax <= 0) vmax = 1;
	for (j=0; j<m; j++)
	for (i=0; i<m; i++)
	{
		x = -X+2*X*(i+0.5)/m;
		y = X-2*X*(j+0.5)/m;
		v = value (layer, x, y);
		if (!poursuite && x*x+y*y <= l*l) c = 15;
		else if (!poursuite && v >= TMAX/2) c = 8;
		else
		{
			c = (int)(12*v/vmax);
			c = bands[c < 0 ? 0 : c > 11 ? 11 : c];
		}
		col[j][i] = c;
	}
	/* Couleur par couleur, et par segments horizontaux : setcolor est lent */
	for (c=0; c<16; c++)
	{
		setcolor (c);
		for (j=0; j<m; j++)
		for (i=0; i<m; i++)
		{
			if (col[j][i] != c) continue;
			for (i0=i; i+1<m && col[j][i+1] == c; i++);
			fillrectangle (MARGIN+i0*q, MARGIN+j*q,
				MARGIN+(i+1)*q, MARGIN+(j+1)*q);
		}
	}
	/* la voiture, dirigee vers la droite */
	setcolor (15);
	line (MARGIN+SIZE/2, MARGIN+SIZE/2, MARGIN+SIZE/2+20, MARGIN+SIZE/2);
}

/* Option -b : carte provisoire apres s balayages, ou (poursuite) a m pas
   de la fin du jeu. L'echelle des couleurs est la meme pour toutes les
   cartes : vmax = valeur finale maximale pour la poursuite ; pour l'homicide,
   ou elle n'est pas encore connue, majorant du temps de poursuite directe. */
void show_progress (int s, int m)
{
	if (every_traj > 0) cleardevice ();	/* restes de trajectoires */
	if (poursuite)
	{
		draw_value (m, max_value (nlayers));
		printf ("\rTemps restant %.2f  ", m*dt);
	}
	else
	{
		draw_value (0, (2*PI*v1/k+sqrt(2)*X)/(v1-v2));
		if (every_traj == 0) printf ("\rBalayage %d  ", s);
	}
	fflush (stdout);
	usleep (100000);
}

double speed = 1;		/* option -v, animation : temps du jeu par seconde */
double viewx, viewy, viewsize;	/* derniere vue de draw_traj_view */

/* Trajectoires dans le plan : voiture en rose, pieton en vert clair.
   (x0,y0) = coin inferieur gauche de la vue, size = son cote */
void draw_traj_view (double x0, double y0, double size)
{
int i;
double s = SIZE/size;
#define GX(x) (MARGIN+(int)(s*((x)-x0)))
#define GY(y) (MARGIN+SIZE-(int)(s*((y)-y0)))
	viewx = x0;
	viewy = y0;
	viewsize = size;
	cleardevice ();
	setcolor (12);
	circle (GX(trx1[0]), GY(try1[0]), 5);
	for (i=1; i<trn; i++)
		line (GX(trx1[i-1]), GY(try1[i-1]), GX(trx1[i]), GY(try1[i]));
	if (!poursuite) circle (GX(trx1[trn-1]), GY(try1[trn-1]), (int)(s*l));
	if (closest >= 0)
		circle (GX(trx1[closest]), GY(try1[closest]), (int)(s*l));
	setcolor (10);
	circle (GX(trx2[0]), GY(try2[0]), 5);
	if (closest >= 0) circle (GX(trx2[closest]), GY(try2[closest]), 2);
	for (i=1; i<trn; i++)
		line (GX(trx2[i-1]), GY(try2[i-1]), GX(trx2[i]), GY(try2[i]));
}

/* Vue ajustee a la trajectoire */
void draw_traj ()
{
int i;
double x0 = 1e30, x1 = -1e30, y0 = 1e30, y1 = -1e30;
	for (i=0; i<trn; i++)
	{
		x0 = fmin (x0, fmin (trx1[i], trx2[i]));
		x1 = fmax (x1, fmax (trx1[i], trx2[i]));
		y0 = fmin (y0, fmin (try1[i], try2[i]));
		y1 = fmax (y1, fmax (try1[i], try2[i]));
	}
	draw_traj_view (x0, y0, fmax (fmax (x1-x0, y1-y0), 1e-6));
}

/* Option -s : trajectoire obtenue si les deux joueurs se fient a la valeur
   provisoire apres s balayages ou (poursuite) trajectoire optimale du jeu
   de duree m pas. La vue, centree sur le depart de la voiture, est la meme
   pour toutes les trajectoires. */
void show_traj (int s, int m)
{
double cost, t, d, half;
	cost = simulate_from (m, startx, starty, starta, 0, 0, NULL);
	if (poursuite)
		printf ("Duree %.2f : valeur %.3f, cout simule %.3f\n", m*dt,
			value (m, startx, starty), cost);
	else
	{
		t = value (0, startx, starty);
		printf ("Balayage %d : ", s);
		if (t >= TMAX/2) printf ("V = pas de capture, ");
		else printf ("V = %.3f, ", t);
		if (cost >= TMAX) printf ("simulation sans capture\n");
		else printf ("capture simulee a %.3f\n", cost);
	}
	fflush (stdout);
	if (!graph) return;
	d = sqrt (startx*startx+starty*starty);
	t = poursuite ? T : exact (startx, starty);
	if (t < 0) t = (2*PI*v1/k+d)/(v1-v2);
	half = d+v2*t+(poursuite ? 0 : v1/k);
	draw_traj_view (-half, -half, 2*half);
	usleep (200000);
}

double dodge (double x, double y, double a);

/* Calcule et affiche le resultat pour le pieton en (x,y) dans le plan, la
   voiture ayant le cap a. Renvoie le cout de la trajectoire simulee, qui reste
   dans trx1, etc. */
double result (double x, double y, double a)
{
double xr, yr, v, cost, cu = 0;
	xr = x*cos(a) + y*sin(a);
	yr = -x*sin(a) + y*cos(a);
	v = value (nlayers, xr, yr);
	closest = -1;
	cost = 0;
	if (poursuite || v < TMAX/2) cost = simulate (xr, yr, a, 0, 0, &cu);
	if (fabs (x) < 1e-12) x = 0;	/* arrondis de la rotation */
	if (fabs (y) < 1e-12) y = 0;
	printf ("\nPieton en (%g,%g), cap de la voiture %g degres\n", x, y, a*180/PI);
	if (poursuite)
		printf ("Valeur du jeu : %.3f   cout simule : sl1=%.3f sl2=%.3f\n",
			v, cost, cu-cost);
	else if (v >= TMAX/2)
	{
		printf ("Le pieton s'echappe\n");
		fflush (stdout);
		cost = dodge (x, y, a);
	}
	else if (xr*xr+yr*yr <= l*l)
		printf ("Capture immediate\n");
	else
		printf ("Temps de capture : %.3f   simule : %.3f\n", v, cost);

	if (poursuite || (v < TMAX/2 && xr*xr+yr*yr > l*l))
		if (fabs(cost-v) > 0.05*v)
			printf ("ATTENTION : simulation et valeur different de plus de 5 %% ;\n"
				"position proche d'une barriere ou grille trop grossiere (-g)\n");
	fflush (stdout);
	return cost;
}

/* ------------------------------------------------------------------ */
/* Partie contre l'ordinateur (option -j)                              */

int human = 0;			/* 'v' : le joueur conduit la voiture, 'p' : il est le pieton */

/* Pour le pieton de l'ordinateur : valeur et rayon de capture du jeu ou ce rayon
   est agrandi d'une maille. Avec la vraie V, lissee par la grille autour de la
   barriere, il la longe de trop pres et finit par la franchir ; cette marge de
   prudence l'evite presque toujours. */
double *Vprudent, lprudent;

/* Echange le vrai jeu et le jeu prudent */
void swap_prudent ()
{
double *w = V, r = l;
	V = Vprudent;
	l = lprudent;
	Vprudent = w;
	lprudent = r;
}

void solve_prudent ()
{
int e = every, et = every_traj;
	Vprudent = calloc ((size_t)n*n, sizeof(double));
	if (Vprudent == NULL)
	{
		fprintf (stderr, "Memoire insuffisante\n");
		exit (1);
	}
	lprudent = l+dx;
	every = every_traj = 0;
	swap_prudent ();
	solve_homicide ();
	swap_prudent ();
	every = e;
	every_traj = et;
}

double game_value (double x, double y)
{
	return value (0, x, y);
}

/* Voiture de l'ordinateur ; si le pieton peut s'echapper, toutes les commandes
   se valent : elle se dirige simplement vers lui */
double game_car (double x, double y)
{
int iu, ip;
double d;
	if (minmax (0, x, y, &iu, &ip) < TMAX/2) return U[iu];
	d = 10*atan2 (y, x);
	return d > 1 ? 1 : d < -1 ? -1 : d;
}

/* Pieton de l'ordinateur ; s'il peut s'echapper, il fuit tout droit tant que
   cela ne le ramene pas entre les barrieres */
double game_ped (double x, double y, double u)
{
int iu, ip, away;
double x1, y1;
	swap_prudent ();
	iu = (int)floor ((u+1)*(nu-1)/2+0.5);
	if (best_ped (0, x, y, iu, 1e30, &ip) >= TMAX/2)
	{
		away = ((int)floor (atan2 (y, x)*NPSI/(2*PI)+0.5)+NPSI)%NPSI;
		move (x, y, iu, away, &x1, &y1);
		if (value (0, x1, y1) >= TMAX-1e-6) ip = away;
	}
	swap_prudent ();
	return 2*PI*ip/NPSI;
}

/* Esquive, quand le pieton peut s'echapper. V y est constante : elle ne dit pas
   quoi faire, et les deux joueurs prendraient la premiere commande de la liste.
   On les simule donc avec les strategies du jeu, pendant TDODGE. (x,y) =
   position du pieton dans le plan ; la trajectoire est rangee dans trx1, etc.
   Renvoie TMAX, ou le temps de capture si le pieton se fait prendre. */
#define TDODGE 30.
#define HSTEP 0.02

double dodge (double x, double y, double a)
{
Game g = { 0, v1, v2, k, l, speed, game_value, TMAX/2, game_car, game_ped };
Position p = { 0, 0, 0, a, x, y };
double xr, yr, u, d, dmin = 1e30;
int i, n = (int)(TDODGE/HSTEP+0.5), end = 0;
	if (Vprudent == NULL) solve_prudent ();
	for (i=0; ; i++)
	{
		trt[i] = p.t;
		tra[i] = p.a;
		trx1[i] = p.x1;
		try1[i] = p.y1;
		trx2[i] = p.x2;
		try2[i] = p.y2;
		trn = i+1;
		d = hypot (p.x2-p.x1, p.y2-p.y1);
		if (d < dmin)
		{
			dmin = d;
			closest = i;
		}
		if (end || i == n) break;
		xr = (p.x2-p.x1)*cos(p.a) + (p.y2-p.y1)*sin(p.a);
		yr = -(p.x2-p.x1)*sin(p.a) + (p.y2-p.y1)*cos(p.a);
		u = game_car (xr, yr);
		end = game_move (&g, &p, u, p.a+game_ped (xr, yr, u), v2, HSTEP);
	}
	if (end)
	{
		closest = -1;
		printf ("mais il se fait prendre a t = %.2f dans la simulation : position trop\n"
			"proche d'une barriere ou grille trop grossiere (-g). Voir chauffeur.\n", p.t);
		return p.t;
	}
	printf ("Esquive simulee pendant %g : la voiture s'approche au plus a %.3f\n"
		"(a t = %.2f), sans capture puisque l = %g\n", TDODGE, dmin, trt[closest], l);
	return TMAX;
}

void play_from (double xr, double yr, double a)
{
Game g = { human == 'v', v1, v2, k, l, speed, game_value, TMAX/2, game_car, game_ped };
Position p = { 0, 0, 0, a, xr*cos(a)-yr*sin(a), xr*sin(a)+yr*cos(a) };
	play_game (&g, p);
}

/* ------------------------------------------------------------------ */

/* Montre la carte de V, sur laquelle on choisit a la souris autant de
   positions qu'on veut, et les trajectoires correspondantes.
   cost = resultat deja calcule pour la position initiale (x,y) */
void explore (double x, double y, double a, double cost)
{
double xr, yr;
int first, r;
	xr = x*cos(a) + y*sin(a);
	yr = -x*sin(a) + y*cos(a);
	for (first=1; ; first=0)
	{
		cleardevice ();
		draw_value (nlayers, max_value (nlayers));
		printf ("\nCarte de la valeur (repere de la voiture)\n");
		r = choose_position (first, -X, -X, 2*X, X, &xr, &yr);
		if (r == 0) break;
		if (r == 2)
			cost = result (xr*cos(a)-yr*sin(a), xr*sin(a)+yr*cos(a), a);
		if (!poursuite && xr*xr+yr*yr <= l*l) continue;
		if (human)
		{
			play_from (xr, yr, a);
			continue;
		}
		draw_traj ();
		pause_input ("Voiture en rose, pieton en vert. Entree ou clic : suite");
		/* le dernier pas n'est parcouru que jusqu'a la capture */
		path.n = trn;
		animation (&path, poursuite ? trt[trn-1] : fmin (cost, trt[trn-1]), speed,
			viewx, viewy, viewsize, poursuite ? 0 : l);
	}
}

/* Option -s : choix de la position avant le calcul, sur un plan ou ne figurent
   que la voiture et la cible puisque V n'est pas encore connue */
void choose_start (double *x, double *y)
{
double s = SIZE/(2*X);
int c = MARGIN+SIZE/2;
	cleardevice ();
	setcolor (8);
	line (MARGIN, MARGIN, MARGIN+SIZE, MARGIN);
	line (MARGIN+SIZE, MARGIN, MARGIN+SIZE, MARGIN+SIZE);
	line (MARGIN+SIZE, MARGIN+SIZE, MARGIN, MARGIN+SIZE);
	line (MARGIN, MARGIN+SIZE, MARGIN, MARGIN);
	setcolor (12);
	if (!poursuite) circle (c, c, (int)(s*l));
	line (c, c, c+20, c);
	printf ("\nPosition de depart (repere de la voiture, dirigee vers la droite)\n");
	while (choose_position (1, -X, -X, 2*X, X, x, y) == 2 &&
	       !poursuite && *x**x+*y**y <= l*l)
		printf ("Capture immediate : choisir un autre point\n");
}

void usage ()
{
	fprintf (stderr,
"chauffeur_isaacs [-p] [-n] [-t] [-w v2] [-l l] [-x x] [-y y] [-a angle] [-g n] [-b k] [-s k] [-v vitesse] [-j v|p]\n"
"  -p  jeu de poursuite de chauffeur.c (v1=5 v2=3 L=2 T=3)\n"
"      sinon chauffeur homicide (v1=1, rayon de braquage 1)\n"
"  -n  sans affichage graphique\n"
"  -t  verifications\n"
"  -w  vitesse du pieton (homicide : 0 <= v2 < 1)\n"
"  -l  rayon de capture (homicide), ou L (poursuite)\n"
"  -x -y  position initiale du pieton, la voiture etant en (0,0) ;\n"
"      on peut ensuite en choisir d'autres a la souris\n"
"  -a  cap initial de la voiture en degres (0 = axe des x)\n"
"  -g  nombre de points de la grille par cote\n"
"  -b  affiche la carte de la valeur pendant le calcul, tous les k balayages\n"
"      (poursuite : apres le calcul, tous les k pas de temps en partant de la fin)\n"
"  -s  affiche la trajectoire obtenue avec la valeur provisoire, tous les\n"
"      k balayages (poursuite : trajectoires optimales de jeux de plus en plus\n"
"      longs, tous les k pas de temps) ; avec -n, resultats en texte seulement ;\n"
"      la position de depart est demandee avant le calcul\n"
"  -v  vitesse de l'animation finale (1 = temps reel, une unite de temps par\n"
"      seconde ; 2 = deux fois plus vite ; 0 = pas d'animation)\n"
"  -j  jouer contre l'ordinateur, a la souris : v = conduire la voiture,\n"
"      p = etre le pieton ; -v regle alors la vitesse de la partie\n");
	exit (1);
}

int main (int argc, char **argv)
{
int c, i, test = 0, driver = HERCMONO, mode = HERCMONOHI, ng = 0;
double w = -1, ll = -1, x = -3, y = 1, a = 0, xr, yr, cost;
	while ((c = getopt (argc, argv, "pntw:l:x:y:a:g:b:s:v:j:")) != -1)
		switch (c)
		{
			case 'p': poursuite = 1; break;
			case 'n': graph = 0; break;
			case 't': test = 1; break;
			case 'w': w = atof (optarg); break;
			case 'l': ll = atof (optarg); break;
			case 'x': x = atof (optarg); break;
			case 'y': y = atof (optarg); break;
			case 'a': a = atof (optarg)*PI/180; break;
			case 'g': ng = atoi (optarg); break;
			case 'b': every = atoi (optarg); if (every < 1) usage (); break;
			case 's': every_traj = atoi (optarg); if (every_traj < 1) usage (); break;
			case 'v': speed = atof (optarg); break;
			case 'j': human = optarg[0]; if (human != 'v' && human != 'p') usage (); break;
			default: usage ();
		}
	if (poursuite)
	{
		v1 = 5;
		v2 = 3;
		k = v1/(ll > 0 ? ll : 2);
		X = 12;
		n = 161;
	}
	else if (ll > 0) l = ll;
	if (w >= 0) v2 = w;
	if (ng > 0) n = ng;
	if (speed < 0 || n < 11 || (!poursuite && (v2 >= v1 || l >= X))) usage ();

	if (human && (poursuite || !graph || speed == 0))
	{
		fprintf (stderr, "-j ne s'utilise pas avec -p, -n ou -v 0\n");
		exit (1);
	}

	/* position relative dans le repere de la voiture */
	xr = x*cos(a) + y*sin(a);
	yr = -x*sin(a) + y*cos(a);
	startx = xr;
	starty = yr;
	starta = a;

	setup ();
	printf ("%s : v1=%g v2=%g %s=%g, grille %dx%d, dt=%.4f\n",
		poursuite ? "Jeu de poursuite" : "Chauffeur homicide",
		v1, v2, poursuite ? "L" : "l", poursuite ? v1/k : l, n, n, dt);
	if (graph && getenv ("DISPLAY") == NULL)
	{
		printf ("DISPLAY non defini : pas d'affichage graphique\n");
		graph = 0;
	}
	if (!graph) every = 0;
	if (graph)
	{
		fflush (stdout);
		initgraph (&driver, &mode, "");
		cleardevice ();
		if (every_traj > 0)
		{
			choose_start (&startx, &starty);
			x = startx*cos(a) - starty*sin(a);
			y = startx*sin(a) + starty*cos(a);
			cleardevice ();
		}
	}

	if (poursuite)
	{
		printf ("Calcul en cours...\n");
		fflush (stdout);
		solve_poursuite ();
		if (every > 0)
		{
			for (i=0; i<nlayers; i+=every) show_progress (0, i);
			show_progress (0, nlayers);
			printf ("\n");
		}
		if (every_traj > 0)
		{
			for (i=every_traj; i<nlayers; i+=every_traj) show_traj (0, i);
			show_traj (0, nlayers);
		}
	}
	else
	{
		i = solve_homicide ();
		if (every > 0 && every_traj == 0) printf ("\n");
		if (i < 0) printf ("ATTENTION : pas de convergence en %d balayages\n", MAXSWEEP);
		else printf ("Convergence en %d balayages\n", i);
		if (human == 'v') solve_prudent ();
	}

	if (test) tests ();

	cost = result (x, y, a);
	if (graph)
	{
		explore (x, y, a, cost);
		restorecrtmode ();
	}
	return 0;
}
