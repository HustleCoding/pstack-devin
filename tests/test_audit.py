import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("pstack_audit", ROOT / "scripts/audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class AuditTests(unittest.TestCase):
    def run_audit(self, skills_root):
        return subprocess.run([str(ROOT / "scripts/audit.py"), "--skills-root", str(skills_root)], capture_output=True, text=True)

    def skeleton_skills(self, folder):
        skills = Path(folder)
        for name in (ROOT / "manifest.txt").read_text().splitlines():
            (skills / name).mkdir()
            (skills / name / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test\n---\n")
        return skills

    def test_repo_audit_passes(self):
        result = self.run_audit(ROOT / "skills")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_codex_leftover_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            skills = self.skeleton_skills(folder)
            with (skills / "correct/SKILL.md").open("a") as file:
                file.write("Spawn a Codex collaboration agent.\n")
            result = self.run_audit(skills)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Codex", result.stdout)

    def test_model_route_leftover_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            skills = self.skeleton_skills(folder)
            with (skills / "correct/SKILL.md").open("a") as file:
                file.write("Use model route `retired role`.\n")
            result = self.run_audit(skills)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing model route referenced by a skill: retired role", result.stdout)

    def test_unknown_route_profile_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "config.md"
            profiles, _ = audit.agent_profiles(ROOT / "agents")
            config.write_text((ROOT / "config.example.md").read_text().replace("pstack-astra-medium", "pstack-missing"))
            _, errors = audit.model_routes(config, profiles)
            self.assertTrue(any("unknown profile" in error for error in errors))

    def test_panel_keeps_all_seats_but_rejects_inheritance_and_writable_reviewers(self):
        profiles, _ = audit.agent_profiles(ROOT / "agents")
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "config.md"
            for entry, valid in [("pstack-astra-medium-readonly", True), ("inherit", False), ("pstack-astra-medium", False)]:
                seats = ", ".join([entry] * 3)
                lines = (ROOT / "config.example.md").read_text().splitlines()
                config.write_text("\n".join(
                    f"- interrogate reviewers: {seats}" if line.startswith("- interrogate reviewers:") else line
                    for line in lines
                ))
                routes, errors = audit.model_routes(config, profiles)
                self.assertEqual(routes["interrogate reviewers"], [entry] * 3)
                self.assertEqual(not errors, valid, errors)

    def test_wrong_effort_and_tools_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            agents = Path(folder)
            profile = agents / "pstack-astra-medium-readonly.md"
            profile.write_text("---\nname: pstack-astra-medium-readonly\ndescription: test\nmodel: gpt-6-3-astra-high\nallowed-tools:\n  - exec\n---\n")
            _, errors = audit.agent_profiles(agents)
            self.assertTrue(any("expected gpt-6-3-astra-medium" in error for error in errors), errors)
            self.assertTrue(any("read-only" in error for error in errors), errors)

    def test_panel_count_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "config.md"
            config.write_text((ROOT / "config.example.md").read_text().replace("- default review panel: 3", "- default review panel: 2"))
            profiles, _ = audit.agent_profiles(ROOT / "agents")
            _, errors = audit.model_routes(config, profiles)
            self.assertTrue(any("interrogate reviewers needs 2 entries" in error for error in errors))

    def test_repo_routes_and_profiles_are_valid(self):
        profiles, profile_errors = audit.agent_profiles(ROOT / "agents")
        self.assertEqual(profile_errors, [])
        _, route_errors = audit.model_routes(ROOT / "config.example.md", profiles)
        self.assertEqual(route_errors, [])

    def test_unapproved_profile_model_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            agents = Path(folder)
            (agents / "pstack-x.md").write_text("---\nname: pstack-x\ndescription: test\nmodel: grok-9\n---\n")
            _, errors = audit.agent_profiles(agents)
            self.assertTrue(any("unapproved model" in error for error in errors))

    def test_parse_model_slugs(self):
        fixture = """
SWE-2 (swe-2)
  aliases: swe
  swe-2-high                                                                 SWE-2 High
  swe-2-max                                                                  SWE-2 Max
Claude Opus 5.5 (claude-opus-5.5)
  claude-opus-5-5-high                                                       Claude Opus 5.5 High
GPT-6.2 Astra (gpt-6.2-astra)
  gpt-6-2-astra-high                                                         GPT-6.2 Astra High
"""
        slugs = audit.parse_model_slugs(fixture)
        self.assertIn("swe-2-max", slugs)
        self.assertIn("claude-opus-5-5-high", slugs)
        self.assertIn("gpt-6-2-astra-high", slugs)
        self.assertNotIn("aliases:", slugs)
        self.assertNotIn("SWE-2", slugs)

    def test_duplicate_frontmatter_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate frontmatter"):
            audit.frontmatter("---\nname: first\nname: second\ndescription: test\n---\n")

    def test_broken_reference_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            skills = self.skeleton_skills(folder)
            with (skills / "correct/SKILL.md").open("a") as file:
                file.write("Read [missing](references/missing.md).\n")
            result = self.run_audit(skills)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("missing Markdown target references/missing.md", result.stdout)


if __name__ == "__main__":
    unittest.main()
