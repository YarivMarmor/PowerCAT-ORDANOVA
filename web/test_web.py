from pathlib import Path
import sys
import unittest
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path(__file__).resolve().parents[1]/"src")]
import numpy as np
from streamlit.testing.v1 import AppTest
from streamlit_app import ROOT,EXAMPLES,image_bytes
from web_model import load_cloud_counts,max_iterations,run_cloud,result_csv
from powercatordanova.core import load_counts,analyze
from powercatordanova.charts import make_figure

class WebTest(unittest.TestCase):
    def test_all_examples_and_seeded_parity(self):
        for name,path in EXAMPLES.items():
            p=ROOT/"examples"/path
            mode="Nominal" if "nominal" in name else "Ordinal"
            d=load_cloud_counts(p.read_bytes())
            ref=analyze(load_counts(p),mode,iterations=100,seed=123)
            r=run_cloud(d,mode,.05,.3,100,123)
            self.assertEqual(ref.observed,r.observed)
            self.assertEqual(ref.p_values,r.p_values)
            self.assertEqual(ref.critical,r.critical)
            self.assertEqual(ref.power,r.power)
            for key in ref.simulated:np.testing.assert_array_equal(ref.simulated[key],r.simulated[key])
            self.assertGreaterEqual(max_iterations(d),10000)
            self.assertIn(b"Research preview",result_csv(r))
    def test_observed_reference_and_graphs(self):
        d=load_cloud_counts((ROOT/"examples"/EXAMPLES["Wine – two-way ordinal"]).read_bytes())
        r=run_cloud(d,"Ordinal",.05,.3,200,12345)
        for key,ss,si in [("A",.0347,4.3028),("B",.1011,12.5259),("AB",.0085,1.0518)]:
            self.assertAlmostEqual(r.observed[key]["variation"],ss,places=4)
            self.assertAlmostEqual(r.observed[key]["si"],si,places=4)
        for kind in ("PDF","CDF"):
            fig=make_figure(r,kind,series="AB",show_markers=True)
            self.assertTrue(image_bytes(fig,"png").startswith(b"\x89PNG"))
    def test_limits_and_preflight(self):
        for raw in [b"",b"I,K,Y\nA,1,nan",b"I,K,Y\nA,1,1e30",b"I,K,Y\nA,1,1\nB,2,1",b"I,K,Y\n"+b"x"*250001]:
            with self.assertRaises(ValueError):load_cloud_counts(raw)
        d=load_cloud_counts(b"I,J,K,Y\na,x,1,1\na,x,2,2\na,y,1,3\na,y,2,2\nb,x,1,1\nb,x,2,2\nb,y,1,1\nb,y,2,2")
        with self.assertRaises(ValueError):run_cloud(d,"Ordinal",.05,.3,100,1)
        with self.assertRaises(ValueError):run_cloud(load_cloud_counts((ROOT/"examples"/EXAMPLES["Wine – two-way ordinal"]).read_bytes()),"Ordinal",.05,.3,50001,1)
    def test_app(self):
        a=AppTest.from_file(str(Path(__file__).with_name("streamlit_app.py"))).run(timeout=30)
        self.assertFalse(a.exception)
        self.assertTrue(a.button[0].disabled)
        a.checkbox(key="confirmed").check().run(timeout=30)
        a.button[0].click().run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.dataframe),2)
        self.assertIn("10,000",a.success[0].value)
        a.radio[0].set_value("CDF").run(timeout=30)
        self.assertFalse(a.exception)
        self.assertIn("10,000",a.success[0].value)
        a.selectbox(key="mode_Wine – two-way ordinal").set_value("Nominal").run(timeout=30)
        self.assertFalse(a.exception)
        self.assertTrue(a.button[0].disabled)
        self.assertEqual(len(a.success),0)

if __name__=="__main__":unittest.main()
