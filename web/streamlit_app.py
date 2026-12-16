"""Browser interface to the v0.5.2 PowerCAT / ORDANOVA research preview."""
from pathlib import Path
import sys
import io
import hashlib
import pandas as pd
import streamlit as st
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/"src"),str(Path(__file__).resolve().parent)]
from powercatordanova.validation import validate_design
from powercatordanova.charts import make_figure
from web_model import load_cloud_counts, max_iterations, run_cloud, result_rows, result_csv, MAX_BYTES

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES={
    "Wine – two-way ordinal": "two_way_ORDANOVA_with_interaction__wine Data Calculation.txt",
    "Welding – two-way nominal": "two_way_CATANOVA_with_interaction_Data_welding.txt",
    "Departments – one-way nominal": "one_way_CATANOVA_Data_Departments.txt",
    "Physics – one-way ordinal": "one_way_ORDANOVA_Data_Departments_Physics.txt",
    "Chlorine – two-way ordinal": "data_water_Chlorine.txt",
    "Water – two-way ordinal": "two_way_ORDANOVA_without_interaction_data_water.txt",
    "Pizza – two-way ordinal": "two_way_ORDANOVA_without_interaction_Pizza Data Calculation.txt",
    "Accidents – two-way ordinal": "two_way_ORDANOVA_with_interaction_Data_accidents leveled.txt",
    "Replicated example – two-way ordinal": "two_way_ORDANOVA_with_interaction_data with rep 2.txt",
    "Wine – alternate repository copy": "two_way_ORDANOVA_with_interaction__wine Data Calculation(1).txt",
}
UPLOAD="Upload frequency table"

def image_bytes(fig,fmt):
    out=io.BytesIO()
    fig.savefig(out,format=fmt,dpi=200)
    return out.getvalue()

def main():
    st.set_page_config(page_title="PowerCAT / ORDANOVA",layout="wide")
    st.title("PowerCAT / ORDANOVA")
    st.caption("Nominal and ordinal analysis of variation · research preview v0.5.2")
    st.warning("Monte Carlo p-values, critical values and power have not been fully validated against the original Excel/VBA tools. One-way inference remains preliminary. Do not use these estimates for consequential decisions without independent verification.")
    with st.sidebar:
        st.header("Experiment inputs")
        source=st.selectbox("Data source",list(EXAMPLES)+[UPLOAD])
        if source==UPLOAD:
            upload=st.file_uploader("Frequency table (TXT/CSV)",type=["txt","csv"])
            st.caption("Comma-separated I,K,Y or I,J,K,Y; complete factorial tables including zero frequencies. Use non-sensitive data; upload is processed on the server.")
            raw=upload.getvalue() if upload is not None and upload.size<=MAX_BYTES else None
            if upload is not None and upload.size>MAX_BYTES:st.error("Maximum file size 250 KB.")
        else:
            raw=(ROOT/"examples"/EXAMPLES[source]).read_bytes()
        if raw is None:
            st.session_state.pop("saved",None)
            st.info("Load a frequency table.")
            st.stop()
        try: design=load_cloud_counts(raw)
        except (ValueError,ArithmeticError) as exc:
            st.session_state.pop("saved",None);st.error(str(exc));st.stop()
        digest=hashlib.sha256(raw).hexdigest()
        mode=st.selectbox("Analysis type",["Ordinal","Nominal"],index=1 if "nominal" in source else 0,key=f"mode_{source}")
        maximum=max_iterations(design)
        iterations=st.number_input("Monte Carlo iterations",100,maximum,min(10_000,maximum),step=100,key=f"runs_{digest}")
        st.caption(f"Maximum for this design: {maximum:,} iterations (cloud resource limit).")
        alpha=st.number_input("Alpha",0.000001,0.999999,0.05,format="%.6f")
        w=st.number_input("Effect size w",0.,100.,0.3,step=0.05)
        seed=st.number_input("Seed",0,2**32-1,12345)
    pre=validate_design(design,mode)
    signature=(digest,mode,iterations,alpha,w,seed)
    if st.session_state.get("saved") and st.session_state.saved[0]!=signature:
        st.session_state.pop("saved")
    st.subheader("Review experiment design")
    a,b,c,d=st.columns(4)
    a.metric("Model",pre.model)
    b.metric("A × B levels",f"{pre.levels_a} × {pre.levels_b}" if pre.factors==2 else str(pre.levels_a))
    c.metric("Response categories",pre.categories)
    d.metric("Observations",f"{pre.observations:,}")
    st.write(f"Group/cell size: **{pre.sample_min}–{pre.sample_max}** · {pre.replication} · A×B interaction: {'estimable' if pre.interaction else 'not estimated'}")
    st.write("Category order:",", ".join(design.labels_k))
    with st.expander("Frequency table and factor order"):
        rows=[]
        for i,a_label in enumerate(design.labels_i):
            for j,b_label in enumerate(design.labels_j):
                for k,cat in enumerate(design.labels_k):
                    rows.append({"A":a_label,"B":b_label,"Category":cat,"Count":int(design.counts[i,j,k])})
        st.dataframe(pd.DataFrame(rows),hide_index=True)
        st.caption("Numeric levels are sorted numerically; other categories follow the input order as in the desktop tool.")
    for message in pre.errors:st.error(message)
    for message in pre.warnings:st.caption(message)
    # Require re-confirmation whenever the input file or mode changes.
    context=(digest,mode)
    if st.session_state.get("review_context")!=context:
        st.session_state["review_context"]=context
        st.session_state["confirmed"]=False
    confirmed=st.checkbox("I confirm this design matches my experiment, including response category order.",key="confirmed",disabled=not pre.ready)
    if st.button("Run analysis",type="primary",disabled=not (pre.ready and confirmed)):
        try:
            bar=st.progress(0,text="Monte Carlo simulation")
            result=run_cloud(design,mode,alpha,w,iterations,seed,lambda n,total:bar.progress(n/total))
            st.session_state.saved=(signature,result)
            bar.empty()
        except (ValueError,ArithmeticError) as exc:
            st.session_state.pop("saved",None);st.error(str(exc))
    if st.session_state.get("saved") and confirmed:
        _,r=st.session_state.saved
        st.success(f"Completed {r.iterations:,} simulations · seed {r.seed}")
        st.subheader("Observed variation and preliminary inference")
        st.dataframe(pd.DataFrame(result_rows(r)),hide_index=True)
        st.download_button("Export results (CSV)",result_csv(r),"powercat_results.csv","text/csv")
        st.subheader("Graph display")
        st.caption("PDF/CDF settings affect the display only; they never rerun Monte Carlo.")
        c1,c2,c3,c4=st.columns(4)
        series=c1.selectbox("Components",["All"]+list(r.simulated))
        display_range=c2.selectbox("X range",["99.5","99","full"])
        bin_mode=c3.selectbox("Histogram bins",["auto","manual"])
        manual_bins=c4.number_input("Manual bins",2,5000,80,disabled=bin_mode=="auto")
        p1,p2,p3=st.columns(3)
        pdf_display=p1.selectbox("PDF curves",["Both","Empirical","Smoothed"])
        smoothing=p2.slider("KDE bandwidth factor",.2,5.,1.,.1,disabled=pdf_display=="Empirical")
        markers=p3.checkbox("Observed & critical lines")
        kind=st.radio("Graph type",["PDF","CDF"],horizontal=True)
        opts=dict(bin_mode=bin_mode,manual_bins=manual_bins,display_range=display_range,series="Both" if series=="All" else series,show_markers=markers,pdf_display=pdf_display,smoothing=smoothing)
        try:
            fig=make_figure(r,kind,**opts)
            lo,hi=fig.axes[0].get_xlim()
            zoom=st.slider("Zoom within displayed SI range",0,100,(0,100),key=f"zoom_{kind}_{series}_{display_range}")
            if zoom[0]<zoom[1] and zoom!=(0,100):
                fig.axes[0].set_xlim(lo+(hi-lo)*zoom[0]/100,lo+(hi-lo)*zoom[1]/100)
            st.pyplot(fig,width="stretch")
            format=st.selectbox("Graph export format",["PNG","SVG","PDF"])
            mime={"PNG":"image/png","SVG":"image/svg+xml","PDF":"application/pdf"}[format]
            st.download_button(f"Download {kind} graph",image_bytes(fig,format.lower()),f"PowerCAT_{kind}.{format.lower()}",mime)
        except (ValueError,ArithmeticError) as exc:st.error(f"Graph settings: {exc}")
    with st.expander("Research publications and limitations"):
        st.markdown("[Two-way ORDANOVA (2021)](https://doi.org/10.1016/j.jspi.2021.04.005) · [Interlaboratory consensus power (2024)](https://doi.org/10.1088/1681-7575/ad5846) · [Source and Windows release](https://github.com/YarivMarmor/PowerCAT-ORDANOVA)")
        st.write("The original numerical engine, design review and graph computations are unchanged. Unbalanced two-way designs are not supported. Cloud bounds: 250 KB input, 2,000 factorial cells (including zero counts), 10 million observations, 50,000 iterations and 20 million simulated design cells per run. Uploaded files are temporarily written for the original parser and deleted when parsing finishes. Use non-sensitive data only.")

if __name__=="__main__":main()
