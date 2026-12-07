# Compilation de l'implémentation de référence (pl-v12)
pl-v12: pl-v12.c schedule.c schedule.h
	cc -g -fno-stack-protector -fno-stack-clash-protection -o pl-v12 pl-v12.c schedule.c

# Version en cours de nettoyage (pl-v13)
pl-v13: pl-v13.c schedule.c schedule.h
	cc -g -fno-stack-protector -fno-stack-clash-protection -o pl-v13 pl-v13.c schedule.c

# Version en cours de développement (pl-v14)
pl-v14: pl-v14.c
	cc -g -O2 -DGLOBAL -o pl-v14 pl-v14.c

# Version en cours de développement (pl-v15)
pl-v15: pl-v15.c
	cc -g -O2 -DGLOBAL -o pl-v15 pl-v15.c

clean:
	rm -f pl-v12 pl-v13 pl-v14 pl-v15
