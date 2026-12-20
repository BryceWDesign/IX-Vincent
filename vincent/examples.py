"""Explicitly hypothetical examples, not real-world recommendations."""
from .core import Problem


def action(name, pre, add, rem=(), cost=1, conventional=True, status='available'):
    return dict(name=name, requires=list(pre), adds=list(add), removes=list(rem), cost=cost,
                conventional=conventional,status=status)


def mountain(status='unconfirmed'):
    return Problem.parse({'initial':['at_A','truck'],'goal':['at_B'],'unit':'minutes','actions':[
        action('Drive conventional road',['at_A'],['at_B'],['at_A'],240),
        action('Use mountain trail (hypothetical)',['at_A','truck'],['at_B'],['at_A'],40,False,status)]})


def workshop():
    return Problem.parse({'initial':['broken_handle','spare_wood','tool'],'goal':['usable_drawer'],'unit':'minutes','actions':[
        action('Buy replacement handle',['broken_handle'],['usable_drawer'],[],90),
        action('Shape spare wood',['spare_wood','tool'],['handle'],['spare_wood'],12,False),
        action('Install handle',['handle','broken_handle'],['usable_drawer'],['broken_handle','handle'],5,False),
        action('Wait for delivery',[],['package'],[],120)]})

EXAMPLES = {'mountain':mountain,'workshop':workshop}
