import faith
from faith import *
K=60
def reducts(t,k=K):
    out=[t]
    for _ in range(k):
        r=step(t)
        if r is None:
            r=eta(t)
            if r is None: break
        t=r; out.append(t)
    return out
def bnf(t,fuel=0): return reducts(t)[-1]
def eqb(a,b):
    ra,rb=reducts(a),reducts(b)
    sb=set(rb)
    return any(x in sb for x in ra)
faith.nf=bnf; faith.equiv=eqb
def D(name,src): faith.macros[name]=parse(src)
def C(s,label=None):
    e=parse(s); L,R=concl(e)
    print((label or s)[:110]); print('   gauche:',show(L)[:150]); print('   droite:',show(R)[:150]); return L,R
D('PIMP',"^a ^b (prop a (prop b (prop (imp a b) = [*])))")
D('Ups',"(^y (imp (y y) p1)) (^y (imp (y y) p1))")
print("Ups ≡ imp Ups p1 (bornee):",eqb(parse("Ups"),parse("imp (Ups) p1")))
C("$(PIMP Ups p1)","c = $(PIMP Ups p1)")
C("^g ((PIMP Ups p1) ; $(g (prop p1 (prop (imp Ups p1)))))","F = ^g (PIMP Ups p1 ; $(g ...))")
D('Th',"(^x ^f (f (x x f))) (^x ^f (f (x x f)))")
D('F',"^g ((PIMP Ups p1) ; $(g (prop p1 (prop (imp Ups p1)))))")
L,R=C("Th F","r = Theta F")
print("   gauche ≡ prop Ups ? ",eqb(L,parse("prop Ups")),"; droite ≡ [*] ? ",eqb(R,parse("[*]")))
C("(prop Ups = [*]) ; $((PIMP Ups p1))","H ; $(PIMP Ups p1)  (H = axiome prop Ups = [*])")
