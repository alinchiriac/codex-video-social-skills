"""Mocked onboarding tests: never read or modify the user's MCP configuration."""
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('metricool_setup',ROOT/'skills/metricool-publish/scripts/setup_metricool.py')
setup=importlib.util.module_from_spec(spec);spec.loader.exec_module(setup)


class SetupTests(unittest.TestCase):
    def test_default_is_read_only_and_does_not_print_private_config(self):
        result=SimpleNamespace(returncode=0,stdout=json.dumps({'transport':{'url':setup.URL},'secret':'DO_NOT_PRINT'}))
        with patch.object(setup.shutil,'which',return_value='/fake/codex'), \
             patch.object(setup.subprocess,'run',return_value=result) as run, \
             patch('sys.argv',['setup_metricool.py']),patch('sys.stdout',new_callable=io.StringIO) as output:
            self.assertEqual(setup.main(),0)
            self.assertNotIn('DO_NOT_PRINT',output.getvalue())
            run.assert_called_once_with(['/fake/codex','mcp','get','metricool','--json'],capture_output=True,text=True)

    def test_connect_refuses_to_overwrite_other_endpoint(self):
        result=SimpleNamespace(returncode=0,stdout=json.dumps({'transport':{'url':'https://example.invalid/other'}}))
        with patch.object(setup.shutil,'which',return_value='/fake/codex'), \
             patch.object(setup.subprocess,'run',return_value=result) as run, \
             patch('sys.argv',['setup_metricool.py','--connect']):
            with self.assertRaisesRegex(ValueError,'differs'):setup.main()
            self.assertEqual(run.call_count,1)

    def test_explicit_connect_uses_only_add_and_login_with_mock_cli(self):
        absent=SimpleNamespace(returncode=1,stdout='')
        ok=SimpleNamespace(returncode=0,stdout='')
        with patch.object(setup.shutil,'which',return_value='/fake/codex'), \
             patch.object(setup.subprocess,'run',side_effect=[absent,ok,ok]) as run, \
             patch('sys.argv',['setup_metricool.py','--connect']),patch('sys.stdout',new_callable=io.StringIO):
            self.assertEqual(setup.main(),0)
            self.assertEqual(run.call_args_list[1].args[0],['/fake/codex','mcp','add','metricool','--url',setup.URL])
            self.assertEqual(run.call_args_list[2].args[0],['/fake/codex','mcp','login','metricool'])


if __name__=='__main__':unittest.main()
