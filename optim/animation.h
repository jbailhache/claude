/* Trajectoires a animer, dans le plan. n instants t croissants ;
   (x1,y1) et cap = voiture, (x2,y2) = pieton */
typedef struct
{
	int n;
	double *t, *x1, *y1, *cap, *x2, *y2;
} Path;

/* Montre le deplacement jusqu'a l'instant tend, avec speed unites de temps du
   jeu par seconde. Vue : coin inferieur gauche (vx,vy), cote size ;
   l = rayon de capture (0 : non dessine). Entree ou un clic permet de l'interrompre.
   Propose ensuite de la revoir, et revient quand on a termine. */
void animation (Path *p, double tend, double speed,
		double vx, double vy, double size, double l);
