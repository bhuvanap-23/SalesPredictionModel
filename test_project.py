import unittest
import pandas as pd
import numpy as np
from streamlit.testing.v1 import AppTest
from engine import evaluate

grid=pd.read_csv('data/grid.csv')
sample=grid.query('product_id==41 and store_id==185')

class Engine(unittest.TestCase):
    def test_default(self):
        t,d,w=evaluate(sample,240,2,5,2,100,1,40)
        self.assertEqual((w,t.loc[w,'sold'],t.loc[w,'profit'],t.loc[w,'waste']),(20,223,412,17))
        self.assertEqual(t.loc[0,'sold'],155)

    def test_every_profile(self):
        self.assertEqual(len(grid),40*7*9)
        for _,g in grid.groupby(['product_id','store_id']):
            for days in range(1,8):
                t,d,w=evaluate(g,250,days,4.79,1.25,100,2,40)
                self.assertTrue((t.waste+t.sold==250).all())
                self.assertTrue((t.waste>=0).all())
                self.assertTrue(t.demand.is_monotonic_increasing)
                self.assertTrue(t.loc[w,'eligible'])
                self.assertAlmostEqual(t.loc[w,'score'],t.loc[t.eligible,'score'].max())
                self.assertTrue(np.allclose(t.profit,t.revenue-312.5))

    def test_zero_stock(self):
        t,_,w=evaluate(sample,0,1,5,2,100,0,40)
        self.assertEqual(w,0)
        self.assertFalse(t[['sold','waste','profit']].any().any())

    def test_limits(self):
        for cap in range(0,41,5):
            t,_,w=evaluate(sample,300,2,5,2,100,0,cap)
            self.assertLessEqual(w,cap)
            self.assertEqual(t.loc[w,'profit'],t.profit.max())

    def test_priority(self):
        results=[evaluate(sample,350,2,5,2,100,v,40) for v in [0,1,5,10]]
        waste=[t.loc[w,'waste'] for t,_,w in results]
        self.assertEqual(waste,sorted(waste,reverse=True))
        self.assertGreater(waste[0],waste[-1])

    def test_guardrails(self):
        with self.assertRaises(ValueError): evaluate(sample,-1,2,5,2,100,0,40)
        with self.assertRaises(ValueError): evaluate(sample.iloc[1:],1,2,5,2,100,0,40)
        with self.assertRaises(ValueError): evaluate(grid,1,2,5,2,100,0,40)

    def test_low_support(self):
        g=sample.copy()
        g.loc[g.markdown>0,'support']=49
        self.assertEqual(evaluate(g,500,2,5,2,100,10,40)[2],0)

class Dashboard(unittest.TestCase):
    def test_interactions(self):
        a=AppTest.from_file('app.py',default_timeout=30).run()
        self.assertFalse(a.exception)
        self.assertEqual(len(a.tabs),3)
        a.sidebar.number_input[0].set_value(0).run()
        self.assertTrue(a.info)
        a.sidebar.selectbox[0].select(122).run()
        a.sidebar.slider[1].set_value(0).run()
        self.assertFalse(a.exception)
        a.sidebar.button[0].click().run()
        self.assertFalse(a.exception)
        self.assertEqual(a.sidebar.number_input[0].value,240)
        self.assertEqual(a.sidebar.selectbox[0].value,41)

if __name__=='__main__': unittest.main()
