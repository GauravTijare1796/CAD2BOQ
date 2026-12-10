"""Rule creation rejects unsafe ASTs before persistence; runtime checks remain."""
from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.database import Base
from app.models.models import BOQRule, BOQTemplate, Drawing, User
from app.routers.costing import post_template
from app.schemas.costing import TemplateIn
from app.services.boq_engine.formulas import evaluate_formula, validate_formula


INVALID = ["__import__('os')", 'length.real', 'abs(length)', 'length[0]',
           '(lambda: 1)()', '[length for x in [1]]', 'length if True else height',
           'length ** 2', 'length // height', 'length % height', 'True',
           'unknown', 'area', 'length / 0', 'length / (2 - 2)',
           'length / (1 / 0)', 'length + ' * 22 + 'length']


def body(expression):
    return TemplateIn(name='Safety check', rules=[{
        'key':'wall', 'element_type':'wall', 'description':'Length',
        'formula':expression, 'unit':'m', 'category':'Walls', 'rate':'0'}])


@pytest.mark.parametrize('expression', INVALID)
def test_invalid_formula_rejected_before_any_template_write(tmp_path, expression):
    engine = create_engine('sqlite:///' + (tmp_path / 'formula.db').as_posix())
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as db:
            db.add(User(id=1, username='owner', password_hash='unused'))
            db.flush()
            db.add(Drawing(id=1, owner_id=1, name='safe', filename='safe.dxf', filepath='unused'))
            db.commit()
            with pytest.raises(HTTPException) as error:
                post_template(1, body(expression), db, db.get(User, 1))
            assert error.value.status_code == 422
            # Commit after catching the error: even a later successful transaction
            # cannot accidentally persist a partially validated template.
            db.commit()
        with Session(engine) as db:
            assert db.scalars(select(BOQTemplate)).all() == []
            assert db.scalars(select(BOQRule)).all() == []
    finally:
        engine.dispose()


@pytest.mark.parametrize('expression', ['length / 0', 'length / (2 - 2)', 'length / (1 / 0)'])
def test_constant_zero_division_rejected_by_ast_validation(expression):
    with pytest.raises(ValueError, match='zero'):
        validate_formula(expression, 'm', {'length'})


def test_variable_denominator_is_checked_at_runtime_not_with_dummy_dimensions():
    expression = 'length / (length / height - 1)'
    validate_formula(expression, 'm', {'length', 'height'})
    # 4 / (4 / 2 - 1) = 4. Dummy values length=height=1 would wrongly reject it.
    assert evaluate_formula(expression, {'length':4, 'height':2}, 'm') == Decimal('4.0000')
    with pytest.raises(ValueError):
        evaluate_formula(expression, {'length':2, 'height':2}, 'm')


@pytest.mark.parametrize('value', [-1, True, float('nan'), float('inf'), '1000000000001'])
def test_invalid_measurements_never_produce_a_quantity(value):
    with pytest.raises(ValueError):
        evaluate_formula('length', {'length':value}, 'm')
