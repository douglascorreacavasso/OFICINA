import tkinter as tk,tempfile
from pathlib import Path
from unittest.mock import patch
from oficina.ui import App
from oficina.simulation import verify_report
root=tk.Tk();root.withdraw()
try:
    w=App(root);w.run_sim();assert verify_report(w.project,w.result)
    assert "dimension_coverage" in w.report_text.get("1.0","end")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"r.json"
        with patch("oficina.ui.filedialog.asksaveasfilename",return_value=str(path)):w.save_report()
        assert path.is_file()
        w.measure_text.delete("1.0","end");w.measure_text.insert("1.0","[]")
        with patch("oficina.ui.filedialog.asksaveasfilename",return_value=str(path.with_name("bad.json"))) as dlg:w.save_report()
        assert not dlg.called and not path.with_name("bad.json").exists()
        assert "divergente" in w.status.get()
    print("GUI 5/5: simulação, cobertura, exportação verificada e rascunho divergente bloqueado")
finally:root.destroy()
