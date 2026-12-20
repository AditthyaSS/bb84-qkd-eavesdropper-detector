"""Eve-slider demo: the logic is a plain function (testable), the widget just calls it."""
from .sifting_auditor import run_bb84_session, SECURITY_THRESHOLD


def slider_run(p_eve_percent=0, noise_percent=0, N=256, seed=None):
    """Run one session from slider values (percent) and return (result, summary dict)."""
    p = p_eve_percent / 100.0
    nz = noise_percent / 100.0
    res = run_bb84_session(N=N, p_eve=p, noise=(nz if nz > 0 else None), seed=seed)
    summary = dict(sifted=res.sifted_len, check_bits=res.check_bits, qber=res.qber,
                   theory_qber=0.25 * p, threshold=SECURITY_THRESHOLD, verdict=res.verdict,
                   final_key_len=res.final_key_len, keys_match=res.keys_match)
    return res, summary


def verdict_html(summary):
    safe = summary["verdict"] == "SAFE"
    color, bg = ("#0a7d4f", "#d9f2e6") if safe else ("#b3350a", "#fbe0d6")
    msg = "SAFE - key accepted" if safe else "INTRUSION DETECTED - key discarded"
    return (f"<div style='padding:14px;border-radius:10px;background:{bg};border:2px solid {color};"
            f"font-family:sans-serif'><div style='font-size:26px;font-weight:bold;color:{color}'>{msg}</div>"
            f"<div style='font-size:15px;margin-top:6px'>Measured QBER <b>{summary['qber']*100:.1f}%</b> "
            f"(theory without noise: {summary['theory_qber']*100:.1f}%) &nbsp;|&nbsp; threshold "
            f"{summary['threshold']*100:.0f}% &nbsp;|&nbsp; sifted {summary['sifted']} bits, "
            f"{summary['check_bits']} checked, final key {summary['final_key_len']} bits</div></div>")


def build_slider_widget():
    """Interactive widget for Jupyter / Colab. Returns the widget box (call display() on it)."""
    import ipywidgets as w
    import matplotlib.pyplot as plt
    from IPython.display import display, HTML, clear_output
    from .plotting import plot_session_verdict

    eve = w.IntSlider(value=0, min=0, max=100, step=5, description="Eve rate %", style={"description_width": "90px"},
                      layout=w.Layout(width="480px"))
    noise = w.IntSlider(value=0, min=0, max=10, step=1, description="Noise %", style={"description_width": "90px"},
                        layout=w.Layout(width="480px"))
    nsel = w.Dropdown(options=[128, 256, 512], value=256, description="Qubits N", style={"description_width": "90px"})
    btn = w.Button(description="Run BB84 session", button_style="primary", icon="play")
    out = w.Output()

    def on_click(_):
        with out:
            clear_output(wait=True)
            res, s = slider_run(eve.value, noise.value, nsel.value)
            display(HTML(verdict_html(s)))
            fig = plot_session_verdict(res, save=False)
            plt.show()
    btn.on_click(on_click)
    return w.VBox([w.HTML("<h3>Eve slider - how much is the spy listening?</h3>"), eve, noise, nsel, btn, out])
