/* Trajectoires a animer, dans le plan. n instants t croissants ;
   (x1,y1) et cap = voiture, (x2,y2) = pieton */
typedef struct
{
	int n;
	double *t, *x1, *y1, *cap, *x2, *y2;
} Path;

/* Montre le deplacement jusqu'a l'instant tend, avec speed unites de temps du
   jeu par seconde. Vue : coin inferieur gauche (vx,vy), cote size ;
   l = rayon de capture (0 : non dessine). Si le cercle de capture y est trop
   petit, la vue est agrandie et suit les deux joueurs. Entree ou un clic permet de l'interrompre.
   Propose ensuite de la revoir, et revient quand on a termine. */
void animation (Path *p, double tend, double speed,
		double vx, double vy, double size, double l);

/* Outils partages avec game.c */

/* Horloge, en secondes */
double clock_now (void);

/* Taille du triangle pour qu'il tienne dans un cercle de capture de r pixels
   (0 : pas de cercle) */
double car_size (double r);

#ifdef XlibSpecificationRelease		/* defini par X11/Xlib.h */
/* Triangle de longueur size pointant dans la direction cap, et disque
   (fill = 0 : cercle) */
void draw_car (Drawable d, int x, int y, double cap, double size);
void draw_disc (Drawable d, int x, int y, int r, int fill);
#endif
