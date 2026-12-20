"""Small fictional examples; no actual physical experiment is implied."""
from .examples import action


def analogy_lab():
    return {'transfer': {'problem': {'initial':['ready:cart','empty:crate'],'goal':['filled:crate'],'unit':'hypothetical minutes',
        'actions':[action('Order a filled crate',[],['filled:crate'],[],90)]},
        'target':{'entities':['cart','crate','desk'],'relations':[['cart','fits','crate'],['crate','near','desk']]},
        'episodes':[{'id':'prior_transfer','scene':{'entities':['tray','box'],'relations':[['tray','fits','box']]},
                     'before':[['ready','tray'],['empty','box']], 'after':[['ready','tray'],['filled','box']], 'target_cost':12}]}}


def assumption_lab():
    return {'assumption_review':{'problem':{'initial':['request'],'goal':['received'],'unit':'hypothetical minutes','actions':[
        action('Deliver digitally',['request'],['received'],[],4,False),
        action('Deliver printed copy',['request'],['received','printed'],[],30),
        action('Deliver printed and bound copy',['request'],['received','printed','bound'],[],60)]}, 'soft_goals':['printed','bound']}}
