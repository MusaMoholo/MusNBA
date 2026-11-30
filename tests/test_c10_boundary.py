import unittest
import numpy as np
import json,tempfile
from pathlib import Path
from unittest.mock import patch
from analysis.c10_core import compact_labels,compact_law,compact_gradient,additive_objective,additive_law
from analysis.c03_choices import decode,validate_inputs,CONTEXT,PLAYER
from analysis.c01_core import ContractError

class Boundary(unittest.TestCase):
    def test_padding_and_exact_decoder(self):
        raw=np.arange(96,dtype=float).reshape(12,8)/100;p=compact_law(raw);fault=raw.copy().reshape(2,6,8);fault[:,5,3:]=1e9
        np.testing.assert_array_equal(p,compact_law(fault));e,w,a=decode(p);reconstructed=np.column_stack([(e[:,0,None,None]*w[:,:,None]*a).reshape(2,40),e[:,1:]]);np.testing.assert_allclose(p,reconstructed,atol=1e-15)
    def test_coupled_gradient(self):
        raw=np.arange(96,dtype=float).reshape(12,8)/100;y=np.array([7,42]);labels=compact_labels(y);g,_=compact_gradient(raw,labels)
        for i,j in [(0,7),(5,2),(11,2),(11,7)]:
            plus=raw.copy();minus=raw.copy();plus[i,j]+=1e-5;minus[i,j]-=1e-5
            fn=lambda x:-np.log(compact_law(x)[np.arange(2),y]).sum();numeric=(fn(plus)-fn(minus))/2e-5;self.assertAlmostEqual(g[i,j],numeric,places=7)
        bad=labels.copy();bad[1]=0
        with self.assertRaises(ContractError):compact_gradient(raw,bad)
    def test_additive_gradient(self):
        rng=np.random.default_rng(1);c=rng.normal(size=(3,4));p=rng.normal(size=(3,5,6));u=rng.normal(size=(3,5));y=np.array([0,22,42]);w=rng.normal(size=4*19+6*8)/20;loss,g=additive_objective(w,c,p,u,y,.003)
        for i in [0,31,55,90,123]:
            plus=w.copy();minus=w.copy();plus[i]+=1e-5;minus[i]-=1e-5;numeric=(additive_objective(plus,c,p,u,y,.003)[0]-additive_objective(minus,c,p,u,y,.003)[0])/2e-5;self.assertAlmostEqual(g[i],numeric,places=7)
    def test_future_label_and_truth_feature(self):
        c={k:np.zeros(1) for k in CONTEXT};p={k:np.zeros((1,5)) for k in PLAYER}
        for day in ['2026-01-01','2022-01-01']:
            with self.assertRaises(ContractError):validate_inputs(c,p,[day],True)
        c['current_label']=np.ones(1)
        with self.assertRaises(ContractError):validate_inputs(c,p)
    def test_mapping_fault_and_player_permutation(self):
        for labels in [[43],[-1]]:
            with self.assertRaises(ContractError):compact_labels(labels)
        raw=np.arange(48,dtype=float).reshape(1,6,8)/100;order=[2,0,4,1,3,5];a=compact_law(raw);b=compact_law(raw[:,order]);np.testing.assert_allclose(b[:,:40].reshape(1,5,8),a[:,:40].reshape(1,5,8)[:,order[:5]],atol=1e-15);np.testing.assert_allclose(a[:,40:],b[:,40:])
    def test_generation_rejects_changed_truth_artifact(self):
        from analysis import c01_benchmark as bench,c10_rollout as rollout
        from basketball_common import sha256_file
        with tempfile.TemporaryDirectory() as name:
            folder=Path(name);truth=folder/'box.parquet';truth.write_bytes(b'synthetic pinned truth');plan={'sources':{},'artifacts':{'box.parquet':sha256_file(truth)}};(folder/'plan.json').write_text(json.dumps(plan))
            with patch.object(bench,'WORK',folder),patch.object(bench,'sources',return_value={}):
                self.assertEqual(bench.pinned(),plan);truth.write_bytes(b'synthetic corrupted truth')
                with self.assertRaisesRegex(ContractError,'artifact changed'):rollout.init()

if __name__=='__main__':unittest.main()
