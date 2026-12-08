"""Static styling for the local dashboard header and chart layout."""

HEADER = """
<style>
[data-testid="stMainBlockContainer"] {
    padding-top: 3.85rem;
    padding-bottom: 1rem;
    padding-inline: clamp(0.85rem, 3vw, 2.6rem);
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] { gap: 0.6rem; }
[data-testid="stPlotlyChart"] .modebar-btn { padding-inline: 5px; }
.pal-header {
    display: flex;
    align-items: center;
    gap: 0.8rem;
    padding: 0.65rem 0.9rem;
    border: 1px solid #33475b;
    border-radius: 0.55rem;
    background: #142130;
    color: #edf3fa;
}
.pal-mark {
    display: grid;
    place-items: center;
    width: 2.35rem;
    height: 2.35rem;
    flex: 0 0 2.35rem;
    border-radius: 0.4rem;
    background: #284656;
    color: #97efda;
    font-weight: 700;
    letter-spacing: 0.04em;
}
.pal-header h1 {
    color: inherit;
    margin: 0;
    padding: 0;
    font-size: 1.25rem;
    line-height: 1.2;
}
.pal-header p {
    margin: 0.18rem 0 0;
    color: #b9c8d8;
    font-size: 0.78rem;
}
</style>
<header class="pal-header">
    <span class="pal-mark" aria-hidden="true">PL</span>
    <div><h1>Price Action Lab</h1><p>Historical price action workspace</p></div>
</header>
"""

# Streamlit rebuilds its Plotly element when the figure specification changes.
# Keep interaction state in this browser tab, scoped to a single chart revision.
CHART_STATE = """
<script>
(() => {
    if (window.priceActionLabChartState) return;
    window.priceActionLabChartState = true;
    const states = new Map();
    const bound = new WeakMap();
    const axes = ["xaxis", "xaxis2", "yaxis", "yaxis2"];
    let scheduled = false;

    async function attach(graph) {
        const revision = graph.layout?.meta?.priceActionLabChart;
        if (!revision || !graph._fullLayout || !graph.on || !window.Plotly) return;
        if (bound.get(graph) === revision) return;
        bound.set(graph, revision);
        const previous = states.get(revision);
        if (previous) await window.Plotly.relayout(graph, structuredClone(previous));

        graph.on("plotly_relayout", changes => {
            if (bound.get(graph) !== revision) return;
            const state = states.get(revision) || {};
            if (Object.keys(changes).some(key => key.startsWith("shapes"))) {
                state.shapes = structuredClone(graph.layout.shapes || []);
            }
            for (const axis of axes) {
                if (!Object.keys(changes).some(key =>
                    key.startsWith(axis + ".range") || key === axis + ".autorange"
                )) continue;
                const range = graph._fullLayout[axis]?.range;
                if (range?.length === 2) {
                    state[axis + ".range"] = [...range];
                    state[axis + ".autorange"] = false;
                }
            }
            states.set(revision, state);
            if (states.size > 24) states.delete(states.keys().next().value);
        });
    }

    function scan() {
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            scheduled = false;
            document.querySelectorAll(".js-plotly-plot").forEach(graph => {
                attach(graph).catch(error => {
                    console.warn("Chart state could not be restored", error);
                });
            });
        });
    }
    new MutationObserver(scan).observe(document.body, {childList: true, subtree: true});
    scan();
})();
</script>
"""
