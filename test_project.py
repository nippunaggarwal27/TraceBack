import unittest
from tempfile import TemporaryDirectory
from main import TraceBack, StorageManager, MatchingEngine


class Tests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.app = TraceBack(StorageManager(self.temp.name))

        for name in ("student", "finder"):
            self.app.signup(name, "DemoPass123")

        self.app.login("student", "DemoPass123")

        self.lost = self.app.register(
            "lost", "wallet", "black", "library",
            "black leather wallet"
        )

        self.app.login("finder", "DemoPass123")

        self.found = self.app.register(
            "found", "wallet", "black", "library",
            "black wallet"
        )

    def test_score(self):
        score = MatchingEngine.score(self.lost, self.found)
        self.assertEqual(score, 95)

    def test_category(self):
        self.found.category = "bottle"

        score = MatchingEngine.score(self.lost, self.found)
        self.assertEqual(score, 0)

    def test_login(self):
        result = self.app.login("student", "wrong")
        self.assertFalse(result)

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.app.register(
                "found", "", "black", "library", "wallet"
            )

    def test_persistence(self):
        saved_app = TraceBack(self.app.storage)
        self.assertEqual(len(saved_app.items), 2)

    def test_search(self):
        results = self.app.search("wallet", "found")
        self.assertEqual(len(results), 1)

    def test_edit(self):
        self.app.edit(
            self.found.id, "wallet", "brown",
            "library", "wallet"
        )

        self.assertEqual(self.found.color, "brown")

    def test_permissions(self):
        with self.assertRaises(ValueError):
            self.app.delete(self.lost.id)

    def test_delete(self):
        self.app.delete(self.found.id)
        self.assertEqual(len(self.app.items), 1)

        new_item = self.app.register(
            "found", "wallet", "black",
            "library", "wallet"
        )

        self.assertNotEqual(new_item.id, self.found.id)

    def test_rank(self):
        matches = self.app.matches(self.lost.id)
        self.assertEqual(matches[0][0], 95)

    def test_claim(self):
        self.app.login("student", "DemoPass123")

        claim = self.app.request_claim(
            self.lost.id, self.found.id
        )

        with self.assertRaises(ValueError):
            self.app.resolve_claim(claim["id"], True)

        self.app.login("finder", "DemoPass123")
        self.app.resolve_claim(claim["id"], True)

        self.assertEqual(self.lost.status, "claimed")
        self.assertEqual(self.found.status, "claimed")

    def test_dashboard(self):
        dashboard = self.app.dashboard()
        self.assertEqual(dashboard["type"]["lost"], 1)
    
    def test_auth_check(self):
        self.assertTrue(self.app.login("student", "DemoPass123"))
        self.assertFalse(self.app.login("student", "wrong"))

    def test_register_lost(self):
        item = self.app.register("lost", "keys", "silver", "lab", "keys")
        self.assertEqual(item.type, "lost")

    def test_no_match_score(self):
        self.found.category = "bottle"
        self.assertEqual(MatchingEngine.score(self.lost, self.found), 0)

    def test_reload_items(self):
        reloaded = TraceBack(StorageManager(self.temp.name))
        self.assertEqual(len(reloaded.items), 2)

if __name__ == "__main__":
    unittest.main(verbosity=2)

                                                                                            
