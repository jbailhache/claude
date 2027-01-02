/* Partie contre l'ordinateur */

typedef struct
{
	int human_car;		/* 1 : le joueur conduit la voiture, 0 : il est le pieton */
	double v1, v2;		/* vitesses */
	double k;		/* vitesse angulaire = k * u, |u| <= 1 */
	double l;		/* rayon de capture */
	double speed;		/* unites de temps du jeu par seconde */
	/* Strategies de l'ordinateur et temps de capture, pour le pieton en (x,y)
	   dans le repere de la voiture */
	double (*value) (double x, double y);
	double vmax;			/* au dela : pas de capture */
	double (*car) (double x, double y);		/* commande u */
	double (*ped) (double x, double y, double u);	/* direction du pieton, la
							   voiture jouant u */
} Game;

/* Position dans le plan ; a = cap de la voiture */
typedef struct { double t, x1, y1, a, x2, y2; } Position;

/* Deplacement pendant h ; le pieton va dans la direction psi (dans le plan) a la
   vitesse v <= v2. Renvoie 1 s'il y a capture. */
int game_move (Game *g, Position *p, double u, double psi, double v, double h);

/* Commande de la voiture pour aller vers le point (x,y) du plan */
double steer (Game *g, Position *p, double x, double y, double h);

/* Joue une ou plusieurs parties a partir de start, a la souris */
void play_game (Game *g, Position start);
