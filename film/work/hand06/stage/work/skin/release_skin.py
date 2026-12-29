from pathlib import Path
s=Path("v06e.metal").read_text()
s=s.replace('float dorsal=ramp(-4.5,6.,y-cy);','float dorsal=ramp(-5.,7.,y-cy);').replace('(rad*.50);','(rad*.501);').replace('(rad*.594);','(rad*.604);')
a=s.index('    // Flatten the nail')
b=s.index('    float nailLoad=',a)
s=s[:a]+'''    // The nail boundary is authored on the mesh. Only the bed colouration
    // needs longitudinal coordinates, including the rotated thumbnail.
#ifdef HAND_ATTRIBUTES
    float nail=hand.x, rim=4.*nail*(1.-nail);
    float white=ramp(.763,.962,nz+.082*nx*nx);
    float moon=.26*ramp(-.42,-.83,nz-.134*nx*nx);
#else
    float shape=pow(abs(nx)*abs(nx)*abs(nx)+sq(sq(nz)),.29);
    float nail=mask*ramp(1.085,.947,shape);
    float rim=mask*skinBand(shape-1.047,.077);
    float white=ramp(.63,.84,nz+.13*nx*nx);
    float moon=.27*ramp(-.42,-.81,nz-.08*nx*nx);
#endif
'''+s[b:]
s=s.replace('A negative mask selects the analytic bed.','Rebuild the bed in rest space.').replace('return float4(-1.,saturate(q.fist),0.,.5);','return float4(0.,saturate(q.fist),0.,.5);')
s=s.replace('    float3 tissue=0.;','    float3 tissue=0.;')
s=s.replace('rough=skin.rough;ks=skin.spec;fresnel=.016+.021*skin.nail;', 'rough=skin.rough;ks=skin.spec;')
s=s.replace('    float3 velvet=0,light=0;', '    float3 velvet=0,light=0;')
s=s.replace('    float sunPath=.14+.86*(q.scene==0?1.-inside:1.)','    float sunPath=.14+.86*(q.scene==0?1.-inside:1.)')
Path("v06f.metal").write_text(s)
