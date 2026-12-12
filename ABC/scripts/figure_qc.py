"""Small project-owned layout check used by the portable plotting scripts."""
import json


def require_matplotlib_panel_alignment(fig, json_out=None, **_):
    fig.canvas.draw()
    axes = [ax for ax in fig.axes if ax.get_visible()]
    bounds = [list(ax.get_position().bounds) for ax in axes]
    valid = all(w > 0 and h > 0 and x >= -.02 and y >= -.02
                and x + w <= 1.02 and y + h <= 1.02 for x, y, w, h in bounds)
    if not valid:
        raise ValueError('An axes panel lies outside the figure canvas')
    result = dict(check='axes_inside_canvas', passed=valid, axes_bounds=bounds,
                  scope='Panel bounds only; scientific accuracy and label collisions require separate review')
    if json_out:
        json_out.write_text(json.dumps(result, indent=2), encoding='utf8')
    return result
