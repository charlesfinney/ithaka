import world_v3_frozen as A, world_new as B, numpy as np
for s in range(6):
    w=A.make(s)
    for a in ("none","random","learn","plan","count","oracle","ideal"):
        k=dict(kappa=.2,eps=.1,skip=.9,first=4,greedy=1,rest=.05,child=.2)
        x=A.go(w,a,A.vec(**k),s);y=B.go(w,a,B.vec(**k),s); assert all((p==q).all() for p,q in zip(x,y)),a
    k=dict(kappa=.2,eps=.1,skip=.9,first=4,greedy=1,rest=.05)
    y=B.go(w,'fixed',B.vec(pat=1,**k),s);l=A.go(w,'learn',A.vec(**k),s)
    c=B.go(w,'chem',B.vec(pat=4,gd=1,gs=1,gn=1,gp=1,gx=.5,mu=1,**k),s)
    print([z[1][30:].mean().round(3) for z in(l,y,c)],(c[4]/c[4][0]).round(3))
