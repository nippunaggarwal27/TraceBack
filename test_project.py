import unittest
from tempfile import TemporaryDirectory
from main import TraceBack, StorageManager, MatchingEngine, LostItem, FoundItem

class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.app=TraceBack(StorageManager(self.temp.name))
        for name in ('student','finder'):
            self.app.signup(name,'DemoPass123')
        self.app.login('student','DemoPass123')
        self.lost=self.app.register('lost','wallet','black','library','black leather wallet')
        self.app.login('finder','DemoPass123')
        self.found=self.app.register('found','wallet','black','library','black wallet')
    def test_score(self): self.assertEqual(MatchingEngine.score(self.lost,self.found),95)
    def test_category(self):
        self.found.category='bottle'; self.assertEqual(MatchingEngine.score(self.lost,self.found),0)
    def test_login(self): self.assertFalse(self.app.login('student','wrong'))
    def test_validation(self):
        with self.assertRaises(ValueError): self.app.register('found','','black','library','wallet')
    def test_persistence(self): self.assertEqual(len(TraceBack(self.app.storage).items),2)
    def test_search(self): self.assertEqual(len(self.app.search('wallet','found')),1)
    def test_edit(self):
        self.app.edit(self.found.id,'wallet','brown','library','wallet'); self.assertEqual(self.found.color,'brown')
    def test_permissions(self):
        with self.assertRaises(ValueError): self.app.delete(self.lost.id)
    def test_delete(self):
        self.app.delete(self.found.id); self.assertEqual(len(self.app.items),1)
        new=self.app.register('found','wallet','black','library','wallet'); self.assertNotEqual(new.id,self.found.id)
    def test_rank(self): self.assertEqual(self.app.matches(self.lost.id)[0][0],95)
    def test_claim(self):
        self.app.login('student','DemoPass123'); c=self.app.request_claim(self.lost.id,self.found.id)
        with self.assertRaises(ValueError): self.app.resolve_claim(c['id'],True)
        self.app.login('finder','DemoPass123'); self.app.resolve_claim(c['id'],True)
        self.assertEqual(self.lost.status,'claimed'); self.assertEqual(self.found.status,'claimed')
    def test_dashboard(self): self.assertEqual(self.app.dashboard()['type']['lost'],1)

if __name__=='__main__': unittest.main(verbosity=2)
