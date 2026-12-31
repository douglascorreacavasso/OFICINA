import unittest,math,tkinter as tk
from tkinter import ttk
from oficina.fecho_esferico import Study,assess,assess_receded,section,step,status,transform
from oficina.fecho_esferico_ui import mount
class T(unittest.TestCase):
 def test_cycle(self):
  s='OPEN'
  for a,b in [('close','CLOSED_UNLATCHED'),('press','PRESSED_LATCH'),('release','LATCHED'),('press','PRESSED_RELEASE'),('release','RELEASED'),('open','OPEN')]:
   s=step(s,a);self.assertEqual(s,b)
  self.assertFalse(status(s)['physical_approval'])
 def test_invalid(self):
  for s,a in [('OPEN','press'),('LATCHED','open'),('PRESSED_LATCH','press'),('OPEN','release')]:
   with self.assertRaises(ValueError):step(s,a)
 def test_geometry(self):
  hidden=assess(Study());tangent=assess(Study(pivot_fraction=-1))
  self.assertGreater(hidden['poses_with_overlap'],0);self.assertEqual(tangent['poses_with_overlap'],0);self.assertTrue(tangent['analytic_tangent_control']);self.assertFalse(tangent['physical_approval'])
 def test_rigid(self):
  s=Study();q=section(s,43);x,z=transform(.3,.4,43,s);y,w=transform(-.2,.7,43,s)
  self.assertAlmostEqual(math.hypot(x-y,z-w),math.hypot(.5,-.3),places=12);self.assertEqual(len(q['upper']),242)
 def test_unit_scaling(self):
  a=assess(Study(radius=1));b=assess(Study(radius=2));self.assertEqual(a['poses_with_overlap'],b['poses_with_overlap'])
 def test_bad_params(self):
  for s in (Study(radius=True),Study(radius=0),Study(wall_fraction=1),Study(max_angle=120)):
   with self.assertRaises(ValueError):assess(s)
 def test_receded_ideal(self):
  r=assess_receded(Study());self.assertEqual(r['poses_with_overlap'],0);self.assertEqual(r['tested_poses'],111);self.assertTrue(r['analytic_no_crossing_plane_for_ideal_path']);self.assertEqual(r['state'],'HOLD_trajetoria_ideal_sem_mecanismo');self.assertFalse(r['physical_approval'])
 def test_receded_insufficient(self):
  r=assess_receded(Study(),.05);self.assertGreater(r['poses_with_overlap'],0);self.assertFalse(r['analytic_no_crossing_plane_for_ideal_path']);self.assertEqual(r['state'],'HOLD_interferencia_amostrada')
 def test_receded_envelope_and_rigid(self):
  r=assess_receded(Study());self.assertAlmostEqual(r['sampled_envelope_normalized']['max'][1],2.05);self.assertEqual(section(Study(),30,.25)['hinge_marker'],(-.8,.25))
 def test_ui(self):
  r=tk.Tk();r.withdraw()
  try:
   class A:pass
   a=A();a.status=tk.StringVar(master=r);f=ttk.Frame(r);f.pack();mount(a,f);a.fecho_scan_button();self.assertTrue(a.fecho_scan['poses_with_overlap'])
   self.assertEqual(len(a.fecho_canvas.find_withtag('upper')),1);a.fecho_mode.set('controle tangente ideal');a.fecho_scan_button();self.assertEqual(a.fecho_scan['poses_with_overlap'],0);a.fecho_mode.set('recuado: elevar e girar (ideal)');a.fecho_scan_button();self.assertEqual(a.fecho_scan['state'],'HOLD_trajetoria_ideal_sem_mecanismo');a.fecho_transition('close');a.fecho_transition('press');a.fecho_transition('release');self.assertEqual(a.fecho_latch,'LATCHED')
  finally:r.destroy()

