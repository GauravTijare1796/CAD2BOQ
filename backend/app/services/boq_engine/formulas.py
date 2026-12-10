"""Small arithmetic language, dimension-checked before simpleeval executes it."""
import ast
from decimal import Decimal, InvalidOperation
from simpleeval import SimpleEval

DIMENSIONS = {'length': 1, 'height': 1, 'thickness': 1, 'width': 1,
              'area': 2, 'opening_area': 2, 'count': 0}
UNITS = {'m': 1, 'm2': 2, 'm3': 3, 'nos': 0}


def number(value, *, maximum='1000000000000'):
    try:
        if isinstance(value, bool):
            raise ValueError('Boolean is not a measurement')
        result = Decimal(str(value))
        if not result.is_finite() or result < 0 or result > Decimal(maximum):
            raise ValueError('Number must be finite, nonnegative and within bounds')
        return result
    except (InvalidOperation, TypeError) as error:
        raise ValueError('Invalid number') from error


def validate_formula(expression, unit, names=None):
    if unit not in UNITS or len(expression) > 255:
        raise ValueError('Unsupported unit or oversized formula')
    try:
        tree = ast.parse(expression, mode='eval')
    except (SyntaxError, RecursionError) as error:
        raise ValueError('Invalid formula') from error
    if len(list(ast.walk(tree))) > 80:
        raise ValueError('Formula too complex')

    def dimension(node):
        if isinstance(node, ast.Name) and node.id in DIMENSIONS and (names is None or node.id in names):
            return DIMENSIONS[node.id]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            number(node.value)
            return 0
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
            left, right = dimension(node.left), dimension(node.right)
            if isinstance(node.op, (ast.Add, ast.Sub)):
                if left != right:
                    raise ValueError('Cannot add/subtract different dimensions')
                return left
            return left + right if isinstance(node.op, ast.Mult) else left - right
        raise ValueError('Only measurements, numeric constants and + - * / are allowed')

    if dimension(tree.body) != UNITS[unit]:
        raise ValueError('Formula dimension does not match output unit')
    return tree


def evaluate_formula(expression, inputs, unit):
    tree = validate_formula(expression, unit, inputs)
    names = {k: number(v) for k, v in inputs.items() if k in DIMENSIONS}
    evaluator = SimpleEval(names=names, functions={})
    # Decimal constants avoid binary floating-point rounding in quantities/costs.
    evaluator.nodes[ast.Constant] = lambda node: Decimal(str(node.value))
    try:
        result = evaluator.eval(expression, previously_parsed=tree.body)
        return number(result).quantize(Decimal('.0001'))
    except (ArithmeticError, TypeError, ValueError) as error:
        raise ValueError('Formula produced an invalid quantity') from error
