#!/usr/bin/env python3
"""Test of env-read: python3 test_env_read.py. Fake secrets are assembled from parts."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("env-read")
OPENAI = "sk-" + "proj-" + "A1b2C3d4E5f6" * 4
GITHUB = "ghp" + "_" + "Zx9Yw8Vu7Ts6" * 3
RANDOM = "q7Rk2LmP9xVb" + "3NcT8wZy4HsD"
DB_PASS = "Real" + "Pass" + "w0rd" + "9134"
SLACK_TAIL = "T0AB12CD3" + "/B0EF45GH6/" + "kq83Hd02LmZp" + "Xv71Nc4Tb9Ws"
PEM_BODY = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASC" + "BKcwggSjAgEAAoIBAQC7"
DUMMY_SECRET = "not-a-real-" + "value-123"


def run(folder, *args):
    return subprocess.run([str(TOOL), *args], cwd=folder, text=True, capture_output=True)


class EnvRead(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.folder = Path(self.dir.name)
        (self.folder / ".env.example").write_text("PUSHER_APP_KEY=public-app-key-1\nDB_PASSWORD=\n")
        (self.folder / ".env").write_text("\n".join([
            "APP_URL=http://localhost:8000",
            "DB_HOST=127.0.0.1",
            "DB_PORT=3306",
            "DB_DATABASE=shop",
            "APP_DEBUG=true",
            "export MAIL_HOST=sandbox.smtp.mailtrap.io",
            "DB_PASSWORD=secret",
            "REDIS_PASSWORD=null",
            "MAIL_PASSWORD=",
            "PUSHER_APP_KEY=public-app-key-1",
            "OPENAI_API_KEY=" + OPENAI,
            "SOME_SETTING=" + GITHUB,
            "SESSION_SEED=" + RANDOM,
            "DATABASE_URL=mysql://app:" + DB_PASS + "@db.example.com:3306/shop",
            "SLACK_WEBHOOK_URL=https://hooks.slack.com/services/" + SLACK_TAIL,
            "SEARCH_URL=https://api.example.com/v1?token=" + RANDOM + "&lang=ru",
            "# OLD_OPENAI_KEY=" + OPENAI,
            "# rotate " + GITHUB + " next week",
            'JWT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----',
            PEM_BODY,
            '-----END PRIVATE KEY-----"',
            "AFTER_PEM=visible",
            "DUMMY_SECRET=" + DUMMY_SECRET,
            "MAX_TOKENS=4096",
            "MODEL=gpt-4o-mini-2024-07-18",
            "OMNI_VACANCY_ID=65f1c2a9e4b0d3a1f8c7e2b4",
            "APP_PASSWORD_RESET_URL=http://localhost:5173/reset-password",
            "MAIL_PASSWORD_RESET_URL=https://user:" + DB_PASS + "@mail.example.com/reset",
        ]) + "\n")
        self.out = run(self.folder).stdout

    def tearDown(self):
        self.dir.cleanup()

    def test_settings_print_as_they_are(self):
        for line in ("APP_URL=http://localhost:8000", "DB_HOST=127.0.0.1", "DB_PORT=3306", "DB_DATABASE=shop",
                     "APP_DEBUG=true", "export MAIL_HOST=sandbox.smtp.mailtrap.io", "AFTER_PEM=visible"):
            self.assertIn(line, self.out)

    def test_ids_counts_model_names_and_addresses_print(self):
        for line in ("MAX_TOKENS=4096", "MODEL=gpt-4o-mini-2024-07-18", "OMNI_VACANCY_ID=65f1c2a9e4b0d3a1f8c7e2b4",
                     "APP_PASSWORD_RESET_URL=http://localhost:5173/reset-password",
                     f"MAIL_PASSWORD_RESET_URL=https://user:<hidden, {len(DB_PASS)} chars>@mail.example.com/reset"):
            self.assertIn(line, self.out)

    def test_local_placeholders_and_example_values_print(self):
        for line in ("DB_PASSWORD=secret", "REDIS_PASSWORD=null", "MAIL_PASSWORD=\n", "PUSHER_APP_KEY=public-app-key-1"):
            self.assertIn(line, self.out)

    def test_no_secret_reaches_the_output(self):
        for secret in (OPENAI, GITHUB, RANDOM, DB_PASS, "kq83Hd02LmZp", PEM_BODY, DUMMY_SECRET):
            self.assertNotIn(secret, self.out)

    def test_hidden_values_keep_name_and_length(self):
        self.assertIn(f"OPENAI_API_KEY=<hidden, {len(OPENAI)} chars>", self.out)
        self.assertIn(f"# OLD_OPENAI_KEY=<hidden, {len(OPENAI)} chars>", self.out)

    def test_url_keeps_host_path_and_plain_params(self):
        self.assertIn(f"DATABASE_URL=mysql://app:<hidden, {len(DB_PASS)} chars>@db.example.com:3306/shop", self.out)
        self.assertIn("SLACK_WEBHOOK_URL=https://hooks.slack.com/services/", self.out)
        self.assertIn("&lang=ru", self.out)

    def test_several_files_get_headers(self):
        out = run(self.folder, ".env", ".env.example").stdout
        self.assertIn("== .env\n", out)
        self.assertIn("== .env.example\n", out)

    def test_other_files_are_refused(self):
        (self.folder / "id_rsa").write_text("-----BEGIN OPENSSH PRIVATE KEY-----\n" + PEM_BODY + "\n")
        os.symlink(self.folder / "id_rsa", self.folder / "key.env")
        for name in ("id_rsa", "key.env"):
            done = run(self.folder, name)
            self.assertNotEqual(done.returncode, 0)
            self.assertNotIn(PEM_BODY, done.stdout + done.stderr)

    def test_missing_file_fails(self):
        self.assertNotEqual(run(self.folder, ".env.local").returncode, 0)


if __name__ == "__main__":
    unittest.main()
