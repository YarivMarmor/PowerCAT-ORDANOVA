import tkinter as tk
from pathlib import Path
import numpy as np
import pytest
from powercatordanova.gui import App, auto_scale
from powercatordanova.core import load_counts, analyze

def test_auto_scale():
    assert auto_scale(300,200)==.75
    assert auto_scale(1180,810)==1.
    assert auto_scale(5000,4000)==2.

def test_display_preserves_analysis(monkeypatch,tmp_path):
    try:app=App()
    except tk.TclError:pytest.skip('Graphical display unavailable')
    try:
        app.update();app.geometry('650x450');app.update()
        app.display_size.set('75%');app.apply_scale();app.update()
        assert app.scale==.75
        assert app.viewport.xview()[1]<1 and app.viewport.yview()[1]<1
        data=load_counts(Path(__file__).resolve().parents[1]/'examples'/'data_water_Chlorine.txt')
        app.data=data;app.preflight_ok=True
        result=analyze(data,iterations=100,seed=123)
        before=result.simulated['A'].copy()
        monkeypatch.setattr('powercatordanova.gui.messagebox.showerror',lambda *a,**k:pytest.fail(str(a)))
        app.show_result(result);app.update()
        assert set(app.charts)=={'PDF','CDF'}
        assert len(app.table.get_children())>0
        assert abs(result.observed['A']['si']-1.3601)<.0001
        settings=(app.bin_mode.get(),app.manual_bins.get(),app.smoothing.get(),app.seed.get(),app.runs.get())
        app.display_size.set('200%');app.apply_scale();app.update()
        assert app.scale==2.
        assert app.result is result and np.array_equal(before,result.simulated['A'])
        assert app.viewport.xview()[1]<1 and app.viewport.yview()[1]<1
        app.fit_display();app.update()
        assert app.scale==.75
        assert app.result is result
        assert settings==(app.bin_mode.get(),app.manual_bins.get(),app.smoothing.get(),app.seed.get(),app.runs.get())
        app.view_mode.set('Graph view');app.change_view();app.update()
        assert not app.analysis_panel.winfo_ismapped()
        assert app.charts['PDF'][1].get_tk_widget().winfo_height()>=300
        assert app.result is result
        app.view_mode.set('Combined');app.change_view();app.update()
        assert app.analysis_panel.winfo_ismapped()
        assert app.result is result
        app.redraw();app.update()
        assert app.result is result and np.array_equal(before,result.simulated['A'])
        output=tmp_path/'results.csv'
        monkeypatch.setattr('powercatordanova.gui.filedialog.asksaveasfilename',lambda **kw:str(output))
        app.export()
        assert 'p-value' in output.read_text(encoding='utf-8-sig')
    finally:app.destroy()
