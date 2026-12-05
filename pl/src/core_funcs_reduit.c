proof mkproof(int op, proof x, proof y) { 
	int i; 
	for (i=0; i<nproofs; i++) { 
		if (proofs[i].op == op && proofs[i].sp1 == x && proofs[i].sp2 == y) 
			return proofs+i; 
	} 
	check_memory(); 
	proofs[nproofs].op = op; 
	proofs[nproofs].sp1 = x; 
	proofs[nproofs].sp2 = y; 
	proofs[nproofs].val = NULL;
	return proofs+nproofs++; 
}

proof shift (proof u, proof x) {
	if (x == u) return nxv(x);
	if (x == NULL) return x;
	switch (x->op) {
		case SMB :
		case VAR :
			return x;
		case FNC :
			return fnc(shift(nxv(u),x->sp1));
		default :
			return mkproof(x->op,shift(u,x->sp1),shift(u,x->sp2));
	}
}

proof subst (proof u, proof a, proof b) {
	if (u == a) return b;
	if (a == NULL) return a;
	if (a->op == NXV && a->sp1 == u) return u;
	switch (a->op) {
		case SMB :
		case VAR :
			return a;
		case FNC :
			return fnc(subst(nxv(u),a->sp1,shift(var,b)));
		default :
			return mkproof(a->op, subst(u, a->sp1, b), subst(u, a->sp2, b));
	}
}

int cont (proof x, proof y) {
	if (x == y)
		return 1;
	if (x == NULL)
		return 0;
	switch (x->op) {
		case SMB :
		case VAR :
			return 0;
		default :
			return cont(x->sp1, y) || cont(x->sp2, y);
	}
}

int contsp (proof x, proof y) {
	if (cont(x,y)) return 1;
	if (full_red) return 0;
	if (x == NULL) return 0;
	if (y == NULL) return 0;
	if (x->op != y->op) return 0;
	return contsp(x->sp1,y->sp1) && contsp(x->sp2,y->sp2);
}

int eq (proof x, proof y) {
	if (x == y) return 1;
	if (x == NULL || y == NULL) return 0;
	if (x->op != y->op) return 0;
	if (x->op == SMB) return 0;
	if (!eq(x->sp1,y->sp1)) return 0;
	if (!eq(x->sp2,y->sp2)) return 0;
	return 1;
}

int eqr (proof x, proof y) {
	return 
		eq(x,y) ||
		eq(x,reduce(y)) ||
		eq(reduce(x),y) ||
		eq(reduce(x),reduce(y));
}

proof reduce1step (proof x) {
	proof y;
	if (x == NULL) return x;
	if (x->op == SMB) return x;
	if (x->op == APL && x->sp1->op == FNC)
		return subst(var, x->sp1->sp1, x->sp2);
	if (x->op == FNC && x->sp1->op == APL && x->sp1->sp2->op == VAR) 
		return x->sp1->sp1;
	y = reduce1step(x->sp1);
	if (!eq(y,x->sp1)) {
		return mkproof(x->op, y, x->sp2);
	} else {
		y = reduce1step(x->sp2);
		return mkproof(x->op, x->sp1, y);
	}
}	

proof reduce1 (proof x) {
	return reduce1step(x);
}

proof reduce2 (proof x) {
	proof y, z;
	proof a[MAX];
	int n, i, found;
	if (x == NULL) return x;
	n = 0;
	y = x;
	for (;;)
	{
		a[n++] = y;
		z = reduce1(y);
		if (n >= MAX) break;
		found = 0;
		for (i=0; i<n; i++) {
			if (contsp(z,a[i])) {
				found = 1;
				break;
			} 
		}
		if (found) return y;
		y = z;
	}
	return z;
}

proof reduce (proof x) {
	proof y;
	if (x == NULL) return x;
	if (x->red != NULL) return x->red;
	x->red = x;
	y = reduce2(x);
	x->red = y;
	return y;
}

void sides (proof x, proof *l, proof *r) {
	proof l1, r1, l2, r2;
	if (x == NULL) {
		*l = NULL;
		*r = NULL;
		return;
	}
	switch (x->op) {
		case SMB :
			*l = x;
			*r = x;
			return;
		case EQU : 
			*l = x->sp1;
			*r = x->sp2;
			return;
		case RED :
			sides(reduce(x->sp1),l,r);
			return;
		case RLR :
			sides(x->sp1,l,r);
			*l = reduce(*l);
			*r = reduce(*r);
			return;
		case GTR :
			sides(x->sp1,&l1,&r1);
			sides(x->sp2,&l2,&r2);
			if (eqr(l1,l2)) {
				*l = r1;
				*r = r2;
				return;
			}
			if (eqr(r1,l2)) {
				*l = l1;
				*r = r2;
				return;
			}
			if (eqr(l1,r2)) {
				*l = r1;
				*r = l2;
				return;
			}
			if (eqr(r1,r2)) {
				*l = l1;
				*r = l2;
				return;
			}
			*l = x;
			*r = x;
			return;
		default :
			sides(x->sp1,&l1,&r1);
			sides(x->sp2,&l2,&r2);
			*l = mkproof(x->op,l1,l2);
			*r = mkproof(x->op,r1,r2);
			return;
	}
}

proof side (int s, proof x) {
	if (x == NULL)
		return x;
	if (x->side[LEFT] == NULL || x->side[RIGHT] == NULL) {
		x->side[LEFT] = x;
		x->side[RIGHT] = x;
		sides(x,&(x->side[LEFT]),&(x->side[RIGHT]));
	}
	return x->side[s];
}

proof left (proof x) {
	return side(LEFT,x);
}

proof right (proof x) {
	return side(RIGHT,x);
}
