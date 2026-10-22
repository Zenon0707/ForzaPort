"""Windows entry point; GUI and worker routing are separate modules."""
import sys
from pathlib import Path
import tkinter as tk
from gui import App

if __name__=='__main__':
    if '--worker' in sys.argv:
        from worker_process import dispatch
        dispatch(sys.argv[sys.argv.index('--worker')+1:])
    elif '--installer' in sys.argv:
        import contextlib
        import traceback
        import install_package
        sys.argv.remove('--installer')
        marker=sys.argv.index('--worker-log');log=Path(sys.argv[marker+1]);del sys.argv[marker:marker+2]
        with log.open('w',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
            try:install_package.main()
            except Exception:traceback.print_exc();raise SystemExit(1)
    elif '--smoke-test' in sys.argv:
        root=tk.Tk();root.withdraw();app=App(root);root.update()
        assert [app.tabs.tab(i,'text') for i in range(2)]==['Convert','Settings']
        assert str(app.export_button['state'])=='disabled'
        assert app.primary['text']=='Convert archive'
        root.destroy()
        Path(sys.argv[sys.argv.index('--smoke-test')+1]).write_text('GUI_STARTED_AND_CLOSED_NO_CONVERSION_OR_INSTALL',encoding='utf-8')
    else:
        root=tk.Tk();App(root);root.mainloop()
