module Ord where

 -- Le type s'appelle Ord, comme la classe Ord du Prelude : on masque cette derniere.
 import Prelude hiding (Ord)

 ident x = x

 comp f g x = f (g x)

 data Ord 
  = Zero
  | Suc Ord
  | Lim Ord (Ord -> Ord)

 one = Suc Zero
 two = Suc one

 instance Show Ord where
  show Zero = "Zero"
  show (Suc a) = "(Suc " ++ show a ++ ")"
  show (Lim n f) = "(Lim " ++ show n ++ " " ++ show (f Zero) ++ "," ++ show (f one) ++ "," ++ show (f two) ++",..." ++ ")"

 omega = Lim Zero ident
 omega_plus_one = Suc omega

 omega1 = Lim one ident
 omega2 = Lim two ident

 -- plus a b = b+a
 plus Zero b = b
 plus (Suc a) b = Suc (plus a b)
 plus (Lim n f) b = Lim n (\x -> plus (f x) b)

 -- times a b = b.a
 times Zero b = Zero
 times (Suc a) b = plus b (times a b)
 times (Lim n f) b = Lim n (\x -> times (f x) b)

 -- power a b = b^a
 power Zero b = one
 power (Suc a) b = times b (power a b)
 power (Lim n f) b = Lim n (\x -> power (f x) b)
 
 omega_times_2 = Lim Zero (\x -> plus x omega)

 -- power of a funcion : fpower0 a f = f^a
 fpower0 Zero f = ident
 fpower0 (Suc a) f = comp f (fpower0 a f)
 fpower0 (Lim n g) f = \x -> Lim n (\y -> fpower0 (g y) f x)

 h0 = fpower0 omega
 
 omega_rhsz = h0 Suc Zero
 
 -- cofinality
 cof Zero = Zero
 cof (Suc a) = one
 cof (Lim n f) = Lim n ident

 -- ge a b = b>=a
 -- Sur des arbres contenant des fonctions, la comparaison n'est pas calculable en general :
 --   b >= Lim n f  exige  f x <= b  pour TOUS les x,
 --   Suc a <= Lim n f  exige de TROUVER un x tel que a < f x.
 -- ge n'est utilise que sur les indices des Omega (dans buchholz), qui sont des entiers finis :
 -- on le definit donc exactement sur les ordinaux finis, et on signale une erreur sinon.
 ge Zero b = True
 ge (Suc a) Zero = False
 ge (Suc a) (Suc b) = ge a b
 ge _ _ = error "ge : comparaison non calculable pour un ordinal limite"

 epsilon0 = h0 (\x -> power x omega) Zero

 -- Remarque (Madore et Buchholz) : les regles successeur et limite ci-dessous ne sont
 -- valables que pour un argument alpha appartenant a C(alpha), c'est-a-dire pour les termes
 -- en forme normale des systemes de notation. Sinon la fonction est "bloquee" et le resultat
 -- est trop grand : par exemple psi(zeta0+1) = zeta0 pour Madore (le code donne epsilon_{zeta0+1}),
 -- psi_0(epsilon0+1) = epsilon0 pour Buchholz (le code donne epsilon0.omega).

 -- Madore psi
 madore Zero = epsilon0
 madore (Suc a) = h0 (\x -> power x (madore a)) Zero
 madore (Lim Zero g) = Lim Zero (comp madore g)
 madore (Lim (Suc Zero) g) = Lim Zero (\n -> fpower0 n (comp madore g) (madore Zero))
 
 -- Buchholz psi
 buchholz Zero Zero = one
 buchholz (Suc n) Zero = Lim (Suc n) ident
 buchholz (Lim m h) Zero = Lim m (\x -> buchholz (h x) Zero)
 buchholz n (Suc b) = times omega (buchholz n b)
 -- Cas limite, cofinalite Omega_m (Omega_0 = omega) :
 --  - si m <= n : borne superieure directe, de meme cofinalite ;
 --  - si m = mu+1 > n : diagonalisation, cofinalite omega,
 --      gamma_0 = Omega_mu, gamma_{k+1} = psi_mu (h gamma_k), et le k-ieme terme est psi_n (h gamma_k).
 buchholz n (Lim m h)
   | ge m n    = Lim m (comp (buchholz n) h)
   | otherwise = case m of
       Suc mu -> Lim Zero (\k -> buchholz n (h (fpower0 k (comp (buchholz mu) h) (buchholz mu Zero))))
       _      -> error "buchholz : cofinalite Omega_m avec m limite"
 -- buchholz (plus k m) (Lim m h) = Lim m (comp (buchholz (plus k m)) h)
 -- buchholz n (Lim m h) = Zero

