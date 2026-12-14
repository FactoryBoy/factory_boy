# Copyright: See the LICENSE file.

"""Regression tests for traits overriding SubFactory attributes.

A trait such as ``Trait(foo__value=3)`` must not drop the default value
of ``foo.value`` when the trait is disabled.

See https://github.com/FactoryBoy/factory_boy/issues/542
and https://github.com/FactoryBoy/factory_boy/issues/457.
"""

import unittest

import factory
from factory import fuzzy


class Foo:
    def __init__(self, value=0):
        self.value = value


class Bar:
    def __init__(self, foo):
        self.foo = foo


class FooFactory(factory.Factory):
    class Meta:
        model = Foo

    value = 1


class BarFactory(factory.Factory):
    class Meta:
        model = Bar

    foo = factory.SubFactory(FooFactory, value=2)

    class Params:
        done = factory.Trait(foo__value=3)


class Child:
    def __init__(self, val):
        self.val = val


class Parent:
    def __init__(self, child):
        self.child = child


class ChildFactory(factory.Factory):
    class Meta:
        model = Child

    val = fuzzy.FuzzyChoice([True])


class ParentFactory(factory.Factory):
    class Meta:
        model = Parent

    child = factory.SubFactory(ChildFactory)

    class Params:
        child_true = factory.Trait(child__val=True)


class TraitSubFactoryDefaultTestCase(unittest.TestCase):
    def test_subfactory_default_kept_when_trait_disabled(self):
        # The SubFactory default (value=2) wins over FooFactory's own
        # declaration (value=1) and Foo's model default (value=0).
        self.assertEqual(2, BarFactory.build().foo.value)

    def test_trait_value_used_when_trait_enabled(self):
        self.assertEqual(3, BarFactory.build(done=True).foo.value)

    def test_explicit_override_still_wins(self):
        self.assertEqual(9, BarFactory.build(foo__value=9).foo.value)

    def test_wrapped_factory_declaration_kept_when_trait_disabled(self):
        # No default on the SubFactory itself: fall back to the wrapped
        # factory's declaration instead of dropping the attribute.
        self.assertTrue(ParentFactory.build().child.val)
        self.assertTrue(ParentFactory.build(child_true=True).child.val)

    def test_dict_params_kept_when_trait_disabled(self):
        class ItemFactory(factory.Factory):
            class Meta:
                model = Foo

            value = 1

        class DictFactory(factory.Factory):
            class Meta:
                model = Bar

            foo = factory.Dict({
                'i': factory.List([factory.SubFactory(ItemFactory)]),
                'j': factory.List([factory.SubFactory(ItemFactory)]),
            })

            class Params:
                u = factory.Trait(
                    foo__i=factory.List([
                        factory.SubFactory(ItemFactory, value=2),
                    ]),
                )

        built = DictFactory.build()
        self.assertEqual(['i', 'j'], sorted(built.foo))
        self.assertEqual(1, built.foo['i'][0].value)

        built_u = DictFactory.build(u=True)
        self.assertEqual(['i', 'j'], sorted(built_u.foo))
        self.assertEqual(2, built_u.foo['i'][0].value)
