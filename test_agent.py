import unittest

from agent_runtime import RuntimeAgent
from build_pipeline import CodingAgent


class RuntimeAgentTests(unittest.TestCase):
    def test_ticket_action(self):
        result = RuntimeAgent().handle("Create an issue for login failure", "Teams")
        self.assertIn("TKT-", result["answer"])
        self.assertEqual(result["toolCalls"][0]["tool"], "create_ticket")

    def test_sales_action(self):
        result = RuntimeAgent().handle("Show sales summary")
        self.assertEqual(result["toolCalls"][0]["tool"], "list_sales")


class CodingAgentTests(unittest.TestCase):
    def test_build_pipeline(self):
        result = CodingAgent().build("Build a support agent")
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(len(result["stages"]), 5)


if __name__ == "__main__":
    unittest.main()
