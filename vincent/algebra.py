"""Exact single-variable linear equations; no evaluation of arbitrary syntax."""
import ast
from fractions import Fraction
import re
from .foundations import _bounded

def solve_equation(equation):
    if not isinstance(equation,str) or len(equation)>512 or equation.count('=')!=1:
        raise ValueError('Expected one bounded linear equation in x.')
    def linear(text):
        text=text.strip()
        try:tree=ast.parse(text,mode='eval')
        except (SyntaxError,RecursionError) as e:raise ValueError('Invalid equation expression.') from e
        if sum(1 for _ in ast.walk(tree))>128:raise ValueError('Equation too complex.')
        def checked(a,b):return _bounded(a),_bounded(b)
        def visit(n):
            if isinstance(n,ast.Name) and n.id=='x':return Fraction(1),Fraction(0)
            if isinstance(n,ast.Constant) and type(n.value) in (int,float):
                token=ast.get_source_segment(text,n)
                if not token or not re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)',token):raise ValueError('Expected ordinary numeric literals.')
                return checked(Fraction(0),Fraction(token))
            if isinstance(n,ast.UnaryOp) and type(n.op) in (ast.UAdd,ast.USub):
                a,b=visit(n.operand);return checked(a,b) if isinstance(n.op,ast.UAdd) else checked(-a,-b)
            if isinstance(n,ast.BinOp):
                a,b=visit(n.left);c,d=visit(n.right)
                if isinstance(n.op,ast.Add):return checked(a+c,b+d)
                if isinstance(n.op,ast.Sub):return checked(a-c,b-d)
                if isinstance(n.op,ast.Mult) and not (a and c):return checked(a*d+b*c,b*d)
                if isinstance(n.op,ast.Div) and not c and d:return checked(a/d,b/d)
            raise ValueError('Only linear expressions in x with +, -, *, and division by nonzero constants are supported.')
        return visit(tree.body)
    a,b=linear(equation.split('=')[0]);c,d=linear(equation.split('=')[1]);u,v=_bounded(a-c),_bounded(d-b)
    if not u:return {'status':'identity' if not v else 'inconsistent','solution':'all rationals' if not v else 'none'}
    x=_bounded(v/u)
    assert a*x+b==c*x+d
    return {'status':'solved','solution':str(x),'verified':True}
