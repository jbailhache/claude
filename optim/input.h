/* Attente d'une ligne au clavier ou d'un clic de souris dans la fenetre */

#define INPUT_EOF 0		/* fin de l'entree standard */
#define INPUT_LINE 1
#define INPUT_CLICK 2

/* *pc = premier caractere de la ligne ; (*px,*py) = point clique, en pixels */
int wait_input (char *pc, int *px, int *py);

/* Une ligne ou un clic sont-ils deja arrives ? */
int input_ready (void);

/* Idem pour le clavier seulement */
int keyboard_ready (void);

/* Oublie les clics en attente */
void flush_clicks (void);

/* Attend au plus delay secondes ; renvoie 1 des qu'une ligne ou un clic arrive */
int wait_delay (double delay);

/* Affiche s et attend Entree ou un clic ; renvoie le premier caractere tape,
   0 pour un clic ou la fin de l'entree */
char pause_input (char *s);

/* Choix de la position du pieton sur la carte affichee, dans le repere de la
   voiture. Vue : coin inferieur gauche (vx,vy), cote size ; les coordonnees ne
   doivent pas depasser lim. (*x,*y) = position actuelle, marquee sur la carte.
   first = 1 : Entree conserve cette position ; 0 : Entree termine.
   Renvoie 0 s'il faut terminer, 1 si la position est conservee, 2 si elle a
   ete choisie a la souris. */
int choose_position (int first, double vx, double vy, double size, double lim,
		     double *x, double *y);
