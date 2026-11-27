import copy
import unittest
from desmou.core.docking import default_layout, validate


class WindowLayout(unittest.TestCase):
    def fixture(self):
        value=default_layout()
        value['views'].append({'id':'course-1','kind':'course','ref':'synthetic:course','visible':True,
                               'year':'2026','period':'regular','page':1,'zoom':100})
        value['groups'][1]={'tabs':['course-1'],'active':'course-1'}
        value['schema_version']=3
        value['floating']=[{'id':'course-1','x':-100,'y':0,'width':800,'height':600}]
        return value

    def test_valid_and_legacy(self):
        value=self.fixture()
        self.assertIs(validate(value),value)
        self.assertEqual(validate(default_layout())['schema_version'],2)

    def test_reject_invalid_window_hints(self):
        for patch in ({'id':'home-1'},{'id':'unknown'},{'width':0},{'x':True},{'height':99999},{'secret':'not metadata'}):
            value=self.fixture();value['floating'][0].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError): validate(value)
        value=self.fixture();value['floating'].append(copy.deepcopy(value['floating'][0]))
        with self.assertRaises(ValueError): validate(value)


if __name__=='__main__': unittest.main()
