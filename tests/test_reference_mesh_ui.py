import unittest,tkinter as tk
from tkinter import ttk
from pathlib import Path
import hashlib
from oficina.reference_mesh_ui import inspect_file,mount,CANDIDATE,draw
class Mini:
    def __init__(self,root):self.status=tk.StringVar(master=root)
    def text(self,parent,height):return tk.Text(parent,height=height)
    def settext(self,w,v,readonly):w.configure(state='normal');w.delete('1.0','end');w.insert('1.0',v);w.configure(state='disabled')
class UI(unittest.TestCase):
    def test_native_and_draw(self):
        p=CANDIDATE/'Polyformer-Feet_x2.stl'
        if not p.is_file():self.skipTest('Fixture externa não redistribuída; ponte nativa não homologada')
        before=hashlib.sha256(p.read_bytes()).hexdigest()
        root=tk.Tk();root.withdraw()
        try:
            app=Mini(root);frame=ttk.Frame(root);frame.pack();mount(app,frame)
            app.mesh_load(p)
            self.assertEqual(app.mesh_report['triangles'],2520);self.assertEqual(app.mesh_report['declaredUnit'],'unknown')
            self.assertEqual(draw(app.mesh_canvas,app.mesh_report,'iso'),2520);self.assertEqual(len(app.mesh_canvas.find_withtag('face')),2520)
            app.mesh_axis.set('XZ');self.assertEqual(len(app.mesh_canvas.find_withtag('face')),2520)
            app.mesh_unit.set('inch');app.mesh_load(p);self.assertEqual(app.mesh_report['declaredUnit'],'inch')
            self.assertEqual(app.mesh_report['bounds']['max'],[12.5,12.5,88])
            prior=app.mesh_report
            app.mesh_load(p.with_suffix('.txt'));self.assertIs(app.mesh_report,prior)
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),before)
        finally:root.destroy()
if __name__=='__main__':unittest.main()

