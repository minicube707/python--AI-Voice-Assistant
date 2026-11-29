
import subprocess
import inspect
import unittest
import logging

from unittest.mock import patch, MagicMock

import ai_agent.sandbox as sandbox

class TestRunPythonInSandbox(unittest.TestCase):

    DISPLAY_RESULTS = False

    def setUp(self):
        # Never start the real Docker Desktop from the tests
        patcher = patch("ai_agent.sandbox.ensure_docker_running", return_value=True)
        self.mock_ensure_docker = patcher.start()
        self.addCleanup(patcher.stop)

        logger = logging.getLogger("sandbox")
        self.addCleanup(setattr, logger, "disabled", logger.disabled)
        logger.disabled = True

    @patch("ai_agent.sandbox.subprocess.run")
    @patch("ai_agent.sandbox.time.perf_counter", side_effect=[10.0, 10.5])
    @patch("ai_agent.sandbox.uuid.uuid4")
    def test_successful_execution(
        self, mock_uuid, mock_perf_counter, mock_run
    ):
        """Vérifie une exécution réussie du code Python."""
        mock_uuid.return_value.hex = "12345678abcdef"

        mock_run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout="Hello World\n",
            stderr=""
        )

        result = sandbox.run_python_in_sandbox.func(
            code="print('Hello World')"
        )

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertIn("exit_code: 0", result)
        self.assertIn("Hello World", result)
        self.assertIn("--- stdout ---", result)
        self.assertIn("--- stderr ---", result)

        mock_run.assert_called_once()

        kwargs = mock_run.call_args.kwargs
        self.assertEqual(kwargs["input"], "print('Hello World')")
        self.assertTrue(kwargs["capture_output"])
        self.assertTrue(kwargs["text"])
        self.assertEqual(kwargs["timeout"], sandbox.TIMEOUT)


    @patch("ai_agent.sandbox.subprocess.run")
    @patch("ai_agent.sandbox.time.perf_counter", side_effect=[10.0, 10.5])
    def test_execution_with_error(self, mock_perf_counter, mock_run):
        """Vérifie le retour d'une erreur Python."""
        mock_run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=1,
            stdout="",
            stderr="NameError: name 'x' is not defined"
        )

        result = sandbox.run_python_in_sandbox.func(code="print(x)")

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertIn("exit_code: 1", result)
        self.assertIn("NameError", result)


    @patch("ai_agent.sandbox.subprocess.run")
    @patch("ai_agent.sandbox.time.perf_counter")
    def test_timeout(self, mock_perf_counter, mock_run):
        """Vérifie la gestion d'un dépassement de délai."""
        mock_run.side_effect = [
            subprocess.TimeoutExpired(cmd="docker", timeout=sandbox.TIMEOUT),
            subprocess.CompletedProcess(
                args=["docker", "kill"],
                returncode=0,
                stdout="",
                stderr=""
            )
        ]

        result = sandbox.run_python_in_sandbox.func(code="while True: pass")

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertEqual(
            result,
            f"Timeout: the code exceeded {sandbox.TIMEOUT} seconds."
        )

        self.assertEqual(mock_run.call_count, 2)
        self.assertEqual(
            mock_run.call_args_list[1].args[0][:2],
            ["docker", "kill"]
        )


    @patch("ai_agent.sandbox.subprocess.run")
    def test_docker_not_installed(self, mock_run):
        """Vérifie le cas où Docker est absent du PATH."""
        mock_run.side_effect = FileNotFoundError

        result = sandbox.run_python_in_sandbox.func(code="print('test')")

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertEqual(
            result,
            "Docker is not installed or is not running."
        )


    @patch("ai_agent.sandbox.subprocess.run")
    @patch("ai_agent.sandbox.time.perf_counter", side_effect=[10.0, 10.5])
    def test_docker_error(self, mock_perf_counter, mock_run):
        """Vérifie une erreur Docker, par exemple une image absente."""
        mock_run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=125,
            stdout="",
            stderr="Docker daemon error"
        )

        result = sandbox.run_python_in_sandbox.func(code="print('test')")

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertIn("exit_code: 125", result)
        self.assertIn("Docker daemon error", result)


    @patch("ai_agent.sandbox.subprocess.run")
    def test_unexpected_error(self, mock_run):
        """Vérifie la gestion d'une exception inattendue."""
        mock_run.side_effect = RuntimeError("Unexpected failure")

        result = sandbox.run_python_in_sandbox.func(code="print('test')")

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertEqual(
            result,
            "Unexpected error during code execution."
        )


    def test_truncate_short_output(self):
        """Une sortie courte ne doit pas être modifiée."""
        text = "Hello World"

        result = sandbox._truncate(text)

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertEqual(result, text)


    def test_truncate_long_output(self):
        """Une sortie longue doit être tronquée."""
        text = "a" * (sandbox.MAX_OUTPUT + 100)

        result = sandbox._truncate(text)

        if self.DISPLAY_RESULTS:
            print("\n" + "*" * 30)
            print(f"{inspect.currentframe().f_code.co_name,}")
            print(f"{result=}")

        self.assertEqual(
            result,
            "a" * sandbox.MAX_OUTPUT + "\n...[truncated output]"
        )
        self.assertEqual(
            len(result),
            sandbox.MAX_OUTPUT + len("\n...[truncated output]")
        )


    @patch("ai_agent.sandbox.subprocess.run")
    def test_docker_cannot_be_started(self, mock_run):
        """Docker absent ou impossible à démarrer : un message, pas d'exception."""
        for error in (FileNotFoundError("no docker"), TimeoutError("too slow")):
            with self.subTest(error=type(error).__name__):
                self.mock_ensure_docker.side_effect = error

                result = sandbox.run_python_in_sandbox.func(code="print(1)")

                self.assertIsInstance(result, str)
                mock_run.assert_not_called()
