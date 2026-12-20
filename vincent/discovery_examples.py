"""Synthetic benign examples. All attributes, observations and costs are hypothetical."""
from itertools import product
from .examples import action


def resource_lab():
    # No reuse action is provided in the initial planner. The effect template and
    # past labeled trials are supplied; the concrete pairing is generated.
    features=['source.rigid','source.fits','target.light']
    obs=[]
    for rigid,fits,light in product((False,True),repeat=3):
        obs.append({'features':dict(zip(features,(rigid,fits,light))), 'success':rigid and fits})
    # Remove the one informative negative example for the initial query.
    obs=[o for o in obs if o['features']!={'source.rigid':True,'source.fits':False,'target.light':True} and o['features']!={'source.rigid':True,'source.fits':False,'target.light':False}]
    return {'discovery':{'problem':{'initial':['have:board','have:foam','have:strip','need:drawer'],'goal':['ready:drawer'],'unit':'minutes','actions':[action('Buy replacement',['need:drawer'],['ready:drawer'],cost=90)]},
        'objects':[{'id':'board','kind':'material','features':{'rigid':True,'fits':True}},
                   {'id':'foam','kind':'material','features':{'rigid':False,'fits':True}},
                   {'id':'strip','kind':'material','features':{'rigid':True,'fits':False}},
                   {'id':'drawer','kind':'task','features':{'light':True}}],
        'schemas':[{'name':'reuse','source_kind':'material','target_kind':'task','features':features,'observations':obs,
                    'requires':['have:{source}','need:{target}'],'adds':['ready:{target}'],'removes':[], 'cost':17,'blocked':[]}]}}
