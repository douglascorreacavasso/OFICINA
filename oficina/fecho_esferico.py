"""Fecho esférico: estudo didático 2D, dimensões adimensionais sintéticas."""
import math
from dataclasses import dataclass
@dataclass(frozen=True)
class Study:
    radius:float=1.0
    wall_fraction:float=.15
    pivot_fraction:float=-.8
    max_angle:float=90.0
    def validate(self):
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in (self.radius,self.wall_fraction,self.pivot_fraction,self.max_angle)):raise ValueError('Valores sintéticos inválidos')
        if not .1<=self.radius<=10 or not .03<=self.wall_fraction<=.4 or not -1.2<=self.pivot_fraction<=-.5 or not 0<self.max_angle<=90:raise ValueError('Fora da faixa didática')
        return self
def transform(x,z,theta,s):
    s.validate();t=math.radians(theta);pivot=s.radius*s.pivot_fraction
    return pivot+(x-pivot)*math.cos(t)-z*math.sin(t),(x-pivot)*math.sin(t)+z*math.cos(t)
def shell_samples(s,segments=180,radial=4):
    s.validate()
    if type(segments) is not int or not 20<=segments<=360 or type(radial) is not int or not 2<=radial<=8:raise ValueError('Amostragem inválida')
    for i in range(segments+1):
        a=math.pi*i/segments
        for j in range(radial+1):
            r=s.radius*(1-s.wall_fraction+s.wall_fraction*j/radial)
            yield r*math.cos(a),r*math.sin(a)
def assess(s,steps=90):
    s.validate()
    if type(steps) is not int or not 10<=steps<=180:raise ValueError('Passos inválidos')
    points=list(shell_samples(s));eps=s.radius*1e-6;inner=s.radius*(1-s.wall_fraction);hits=[]
    for i in range(steps+1):
        theta=s.max_angle*i/steps;n=0
        for x,z in points:
            X,Z=transform(x,z,theta,s);r=math.hypot(X,Z)
            if Z< -eps and inner+eps<r<s.radius-eps:n+=1
        if n:hits.append({'theta_deg':theta,'sampled_overlap_points':n})
    return {'state':'HOLD_interferencia_amostrada' if hits else 'no_overlap_in_2D_samples_only','first_overlap':hits[0] if hits else None,'poses_with_overlap':len(hits),'tested_poses':steps+1,'samples_per_pose':len(points),'analytic_tangent_control':s.pivot_fraction==-1 and s.max_angle<=90,'physical_approval':False,'geometry_scope':'2D cross-section only; no hinge/linkage/magnet/spring volume, force or tolerance'}
def assess_receded(s,lift_fraction=.25,steps=90,lift_steps=20):
    """Ideal translated then rotated reference; not a linkage design or real hinge."""
    s.validate()
    if type(lift_fraction) not in (int,float) or not math.isfinite(lift_fraction) or not 0<=lift_fraction<=.5:raise ValueError('Elevação virtual inválida')
    if type(steps) is not int or not 10<=steps<=180 or type(lift_steps) is not int or not 5<=lift_steps<=90:raise ValueError('Amostragem inválida')
    pts=list(shell_samples(s));eps=s.radius*1e-6;inner=s.radius*(1-s.wall_fraction)
    poses=[('lift',0.,lift_fraction*i/lift_steps) for i in range(lift_steps+1)]+[('rotate',s.max_angle*i/steps,lift_fraction) for i in range(1,steps+1)]
    lo=[-s.radius,-s.radius];hi=[s.radius,0.];hits=[]
    for phase,theta,lift in poses:
        n=0
        for x,z in pts:
            X,Z=transform(x,z,theta,s);Z+=lift*s.radius;r=math.hypot(X,Z)
            lo[0]=min(lo[0],X);lo[1]=min(lo[1],Z);hi[0]=max(hi[0],X);hi[1]=max(hi[1],Z)
            if Z< -eps and inner+eps<r<s.radius-eps:n+=1
        if n:hits.append({'phase':phase,'theta_deg':theta,'sampled_overlap_points':n})
    # Lower bound of translated top section: x-pivot >= -R*(1+pivot_fraction), z>=0.
    bound=lift_fraction-max(0,1+s.pivot_fraction)*math.sin(math.radians(s.max_angle))
    return {'state':'HOLD_interferencia_amostrada' if hits else 'HOLD_trajetoria_ideal_sem_mecanismo',
      'first_overlap':hits[0] if hits else None,'poses_with_overlap':len(hits),'tested_poses':len(poses),'samples_per_pose':len(pts),
      'virtual_lift_fraction':lift_fraction,'sampled_envelope_normalized':{'min':[v/s.radius for v in lo],'max':[v/s.radius for v in hi]},
      'analytic_no_crossing_plane_for_ideal_path':bound>=0,'normalized_vertical_lower_bound':bound,
      'physical_approval':False,'geometry_scope':'2D path only; no linkage joint bodies, pivots, magnet/spring or physical feasibility'}
def section(s,theta,lift_fraction=0):

    if not 0<=theta<=s.max_angle or not 0<=lift_fraction<=.5:raise ValueError('Pose fora do estudo')
    def arc(radius,upper):
        return [(radius*math.cos(math.pi*i/120),radius*math.sin(math.pi*i/120)*(1 if upper else -1)) for i in range(121)]
    outer=arc(s.radius,True);inner=arc(s.radius*(1-s.wall_fraction),True)
    return {'upper':[(X,Z+lift_fraction*s.radius) for X,Z in (transform(x,z,theta,s) for x,z in outer+inner[::-1])],'lower':arc(s.radius,False)+arc(s.radius*(1-s.wall_fraction),False)[::-1],'hinge_marker':(s.radius*s.pivot_fraction,lift_fraction*s.radius),'front_marker':(s.radius,0),'theta_deg':theta}
# Abstract latch cycle: no actual spring geometry/stroke/force.
TRANS={('OPEN','close'):'CLOSED_UNLATCHED',('CLOSED_UNLATCHED','press'):'PRESSED_LATCH',('PRESSED_LATCH','release'):'LATCHED',('LATCHED','press'):'PRESSED_RELEASE',('PRESSED_RELEASE','release'):'RELEASED',('RELEASED','open'):'OPEN',('CLOSED_UNLATCHED','open'):'OPEN'}
def step(state,action):
    if (state,action) not in TRANS:raise ValueError('Transição inválida; nenhuma mudança')
    return TRANS[state,action]
def status(state):
    if state not in {'OPEN','CLOSED_UNLATCHED','PRESSED_LATCH','LATCHED','PRESSED_RELEASE','RELEASED'}:raise ValueError('Estado inválido')
    return {'state':state,'magnetic_contact_hypothesis':state in ('CLOSED_UNLATCHED','PRESSED_LATCH','LATCHED','PRESSED_RELEASE'),'latch_symbol_engaged':state in ('LATCHED','PRESSED_RELEASE'),'spring_symbol_compressed':state in ('PRESSED_LATCH','PRESSED_RELEASE'),'physical_approval':False}

