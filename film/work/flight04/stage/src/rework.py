from pathlib import Path
path=Path("src/sets.py");s=path.read_text()
if 'def erratic' in s:quit()
s=s.replace('def polar(s):','''def erratic(s,x,y,z,sx,sy,sz,seed):
    # Rock strata, irregular fractured slopes, lower snow line around the base.
    n,m=(7,12) if s.low else ((17,33) if sx<1.99 else (12,24))
    a=np.linspace(-.82,1.563,n+1)[:,None];b=np.linspace(0,TAU,m+1)[None,:]
    X=C(a)*C(b);Z=C(a)*S(b);Y=S(a)+0.*X
    rough=fbm(1.76*X+.5*Y,1.56*Z+.8*Y,seed+11,4,.59,.51)
    off=(.076*S(2*X+Y*4+seed)+.139*C(3.5*Z+seed*.47))*(1.26-Y)*.62
    norm=1+rough*.36+off
    Xp=X*sx*norm+.27*Y*sx*S(seed)
    Zp=Z*sz*norm+.19*Y*sz*C(seed)
    Yp=Y*sy*(.775+.32*rough)+.116*sy*(X+Z)+.043*sy*C(Y*24+2.77*X)
    s.grid(broadcast(x+Xp,y+Yp,z+Zp),2,extra=rough,smooth=True)
def polar(s):''')
s=s.replace('high*=.37+.63*ramp(passx,56,352)','''high*=.36+.57*ramp(passx,56,352)
    # Open the sunward valley. Rock outcrops rise above the hollows on the left and right.
    def viewcut(x,z,off,h):
        r=np.hypot(x,z-off)
        lateral=np.abs(x+.424*(z-off))
        sides=ramp(lateral,25.+.09*r,89.+.54*r)+ramp(off-z,1,190)
        ridge=fbm(x/205,z/230,4,6,.53,.73)
        upper=h+np.maximum(.1,r)*(.046+.054*ridge+(.174+.183*ridge)*np.minimum(sides,1.))
        return upper
    cap0=viewcut(X,Z,27,0)
    cap1=viewcut(X,Z,2529,280)
    high=np.minimum(high*.694,np.minimum(cap0,cap1)*(.95+.17*fbm(X*.022,Z*.022,52,5,.5,.46)))
    high=np.maximum(0.,high)''')
s=s.replace('peak=280*(1-ramp(r,14,621))','peak=280*(1-ramp(r,14,754))')
s=s.replace('x=side*rr(3.3,10.5);z=rr(-2,7);r0=rr(.26,1.76)','x=side*rr(3.8,10.5);z=rr(-2,7);r0=rr(.26,1.56)')
s=s.replace('x=side*rr(1.75,9.3);z=rr(11,42);r0=rr(.06,.62)','x=side*rr(2.1,14.8);z=rr(9,37);r0=rr(.04,.41)')
s=s.replace('x=side*rr(1.3,6.2);z=rr(2523,2534);r0=rr(.07,.45)','x=side*rr(1.7,8.8);z=rr(2523,2534);r0=rr(.05,.32)')
s=s.replace('x=side*rr(11,336);z=rr(-54,736);r0=rr(1.5,17)','x=side*rr(17,370);z=rr(-54,736);r0=rr(.45,6.5)')
s=s.replace('r0=rr(2,13.5)','r0=rr(1,7.7)')
s=s.replace('s.blob((x,y-.15*r0,z),(r0*rr(.7,1.6),r0*rr(.68,1.68),r0),2,rr(0,1),11,7,.31,rr(0,TAU))','''if z>45 and abs(x+.424*(z-28))<18: continue
        erratic(s,x,y-.16*r0,z,r0*rr(.85,1.76),r0*rr(.65,1.41),r0,i)''')
s=s.replace('r0=min(.13,.008+rr(0,1)**4*.18)','r0=min(.095,.003+rr(0,1)**5*.096)')
s=s.replace('6,4,.26,i)','10,7,.22,i)')
s=s.replace('H=G+M*(195+216*','H=G+.65*M*(127+203*')
s=s.replace('n=93100','n=292000').replace('X=19*S(Z*.0057)+.032*Z+r.uniform(-20,20,n)','X=19*S(Z*.0057)+.032*Z+r.uniform(-16,16,n)').replace('q=r.uniform(.18,.77,n)','q=r.uniform(.19,.61,n)').replace('r.random(n)-.5)*q[:,None]*.62','r.random(n)-.5)*q[:,None]*.113')
s=s.replace('p+broadcast(.24*q,q,.11*q)','p+broadcast(q*(.27+.28*S(Z*.8+X*.66)),q,.09*q)')
s=s.replace('rr(2317,2796)','rr(2317,2796)')
path.write_text(s)

